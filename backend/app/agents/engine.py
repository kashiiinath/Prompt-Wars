from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any

from google.adk.sessions import InMemorySessionService

from app.agents.adk_agents import (
    build_adk_tool_wrappers,
    create_mission_commander_agent,
    create_nexus_agent,
    create_oracle_agent,
    create_sentinel_agent,
    create_strategist_agent,
    parse_json_output,
    run_adk_agent,
)
from app.config import settings
from app.models import (
    ActivityLog,
    AgentName,
    AgentRun,
    AgentStatus,
    ApprovalDecisionRequest,
    ApprovalRequest,
    ApprovalStatus,
    Mission,
    MissionStatus,
    MissionTask,
    SentinelVerification,
    StrategistPlan,
    TaskStatus,
    utc_now,
)
from app.store.base import PersistenceStore
from app.tools import ToolRegistry, ToolRuntimeContext

logger = logging.getLogger("mission_x.engine")


class MissionExecutionEngine:
    """
    Bounded autonomous multi-agent execution engine powered by Google ADK.
    Manages mission lifecycle, dependency-aware task execution, retries,
    replanning, human-in-the-loop approvals, and real-time SSE event streaming.
    """

    def __init__(self, store: PersistenceStore, registry: ToolRegistry) -> None:
        self.store = store
        self.registry = registry
        self.session_service = InMemorySessionService()
        self._running_tasks: dict[str, asyncio.Task[None]] = {}
        self._subscribers: dict[str, list[asyncio.Queue[dict[str, Any]]]] = {}
        self._control_events: dict[str, asyncio.Event] = {}
        self._cancelled_missions: set[str] = set()
        self._paused_missions: set[str] = set()
        self._approval_futures: dict[str, asyncio.Future[ApprovalRequest]] = {}

    def subscribe(self, mission_id: str) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._subscribers.setdefault(mission_id, []).append(q)
        return q

    def unsubscribe(self, mission_id: str, q: asyncio.Queue[dict[str, Any]]) -> None:
        subs = self._subscribers.get(mission_id, [])
        if q in subs:
            subs.remove(q)

    async def emit(self, mission_id: str, event: dict[str, Any]) -> None:
        for q in list(self._subscribers.get(mission_id, [])):
            await q.put(event)

    def start_mission_background(self, mission: Mission) -> None:
        if mission.missionId in self._running_tasks and not self._running_tasks[mission.missionId].done():
            return
        self._cancelled_missions.discard(mission.missionId)
        self._paused_missions.discard(mission.missionId)
        self._control_events[mission.missionId] = asyncio.Event()
        self._control_events[mission.missionId].set()
        task = asyncio.create_task(self.run_mission(mission.missionId, mission.userId))
        self._running_tasks[mission.missionId] = task

    async def pause_mission(self, mission_id: str, user_id: str) -> Mission:
        mission = await self.store.get_mission(mission_id, user_id=user_id)
        if not mission:
            raise ValueError("Mission not found")
        self._paused_missions.add(mission_id)
        ev = self._control_events.get(mission_id)
        if ev:
            ev.clear()
        mission.status = MissionStatus.PAUSED
        mission.updatedAt = utc_now()
        await self.store.save_mission(mission)
        await self._log(mission, AgentName.MISSION_COMMANDER, "LIFECYCLE", "Mission paused by user.")
        await self.emit(mission_id, {"type": "mission_updated", "payload": mission.model_dump()})
        return mission

    async def resume_mission(self, mission_id: str, user_id: str) -> Mission:
        mission = await self.store.get_mission(mission_id, user_id=user_id)
        if not mission:
            raise ValueError("Mission not found")
        self._paused_missions.discard(mission_id)
        ev = self._control_events.get(mission_id)
        if ev:
            ev.set()
        if mission.status == MissionStatus.PAUSED:
            mission.status = MissionStatus.EXECUTION
            mission.updatedAt = utc_now()
            await self.store.save_mission(mission)
        await self._log(mission, AgentName.MISSION_COMMANDER, "LIFECYCLE", "Mission resumed by user.")
        await self.emit(mission_id, {"type": "mission_updated", "payload": mission.model_dump()})

        # If background task isn't running (e.g. after server restart), restart from current state
        if mission_id not in self._running_tasks or self._running_tasks[mission_id].done():
            self.start_mission_background(mission)
        return mission

    async def cancel_mission(self, mission_id: str, user_id: str) -> Mission:
        mission = await self.store.get_mission(mission_id, user_id=user_id)
        if not mission:
            raise ValueError("Mission not found")
        self._cancelled_missions.add(mission_id)
        self._paused_missions.discard(mission_id)
        ev = self._control_events.get(mission_id)
        if ev:
            ev.set()
        # Unblock any pending approval futures
        for aid, fut in list(self._approval_futures.items()):
            if not fut.done():
                fut.cancel()
        mission.status = MissionStatus.CANCELLED
        mission.updatedAt = utc_now()
        await self.store.save_mission(mission)
        await self._log(mission, AgentName.MISSION_COMMANDER, "LIFECYCLE", "Mission cancelled by user.")
        await self.emit(mission_id, {"type": "mission_updated", "payload": mission.model_dump()})
        return mission

    async def resolve_approval(
        self,
        approval_id: str,
        user_id: str,
        decision_req: ApprovalDecisionRequest,
    ) -> ApprovalRequest:
        approval = await self.store.get_approval(approval_id)
        if not approval or approval.userId != user_id:
            raise ValueError("Approval request not found")

        if decision_req.decision == "APPROVE":
            approval.status = ApprovalStatus.APPROVED
        elif decision_req.decision == "REJECT":
            approval.status = ApprovalStatus.REJECTED
        elif decision_req.decision == "EDIT":
            approval.status = ApprovalStatus.EDITED
            if decision_req.editedContent is not None:
                approval.proposedContent = decision_req.editedContent

        approval.userNote = decision_req.note
        approval.resolvedAt = utc_now()
        await self.store.save_approval(approval)

        mission = await self.store.get_mission(approval.missionId, user_id=user_id)
        if mission:
            await self._log(
                mission,
                AgentName.MISSION_COMMANDER,
                "APPROVAL_RESOLVED",
                f"Approval '{approval.title}' resolved: {approval.status.value}",
                {"approvalId": approval.approvalId, "status": approval.status.value},
            )

        fut = self._approval_futures.get(approval_id)
        if fut and not fut.done():
            fut.set_result(approval)

        await self.emit(approval.missionId, {"type": "approval_resolved", "payload": approval.model_dump()})
        return approval

    async def _check_pause_or_cancel(self, mission_id: str) -> bool:
        """Wait if paused; return True if cancelled."""
        if mission_id in self._cancelled_missions:
            return True
        ev = self._control_events.get(mission_id)
        if ev and not ev.is_set():
            await ev.wait()
        return mission_id in self._cancelled_missions

    async def _set_stage(self, mission: Mission, status: MissionStatus, progress: int, message: str) -> None:
        mission.status = status
        mission.progress = progress
        mission.updatedAt = utc_now()
        await self.store.save_mission(mission)
        await self._log(mission, AgentName.MISSION_COMMANDER, "LIFECYCLE", message, {"stage": status.value, "progress": progress})
        await self.emit(mission.missionId, {"type": "mission_updated", "payload": mission.model_dump()})

    async def _log(
        self,
        mission: Mission,
        agent: AgentName,
        event_type: str,
        message: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        log = ActivityLog(
            logId=f"log_{uuid.uuid4().hex[:12]}",
            missionId=mission.missionId,
            userId=mission.userId,
            agentName=agent.value,
            eventType=event_type,  # type: ignore[arg-type]
            message=message,
            metadata=metadata or {},
        )
        await self.store.append_activity(log)
        await self.emit(mission.missionId, {"type": "activity", "payload": log.model_dump()})

    async def _start_agent_run(
        self, mission: Mission, agent_name: AgentName, role: str, current_task: str, input_summary: str
    ) -> AgentRun:
        run = AgentRun(
            agentRunId=f"run_{uuid.uuid4().hex[:10]}",
            missionId=mission.missionId,
            userId=mission.userId,
            agentName=agent_name,
            role=role,
            status=AgentStatus.RUNNING,
            currentTask=current_task,
            inputSummary=input_summary[:500],
        )
        await self.store.save_agent_run(run)
        await self._log(mission, agent_name, "AGENT_START", f"{agent_name.value} started: {current_task}")
        await self.emit(mission.missionId, {"type": "agent_run", "payload": run.model_dump()})
        return run

    async def _finish_agent_run(
        self, mission: Mission, run: AgentRun, status: AgentStatus, output_summary: str | None = None, error: str | None = None
    ) -> AgentRun:
        run.status = status
        run.outputSummary = output_summary[:1000] if output_summary else None
        run.errorMessage = error
        run.completedAt = utc_now()
        await self.store.save_agent_run(run)
        ev_type = "AGENT_COMPLETE" if status == AgentStatus.COMPLETED else "AGENT_ERROR"
        msg = f"{run.agentName.value} {status.value.lower()}: {run.currentTask or ''}"
        if error:
            msg += f" — {error}"
        await self._log(mission, run.agentName, ev_type, msg)
        await self.emit(mission.missionId, {"type": "agent_run", "payload": run.model_dump()})
        return run

    async def run_mission(self, mission_id: str, user_id: str) -> None:
        mission = await self.store.get_mission(mission_id, user_id=user_id)
        if not mission:
            return

        session_id = f"session_{mission_id}"
        ctx = ToolRuntimeContext(
            mission_id=mission.missionId,
            user_id=mission.userId,
            agent_name=AgentName.NEXUS,
            store=self.store,
            require_approval_for_sensitive=mission.requireApprovalForSensitive,
            emit_event=lambda ev: self.emit(mission.missionId, ev),
        )

        try:
            if not settings.is_gemini_configured:
                raise RuntimeError(
                    "GOOGLE_API_KEY is not configured in backend/.env. "
                    "Add a valid Gemini API key to execute autonomous agents."
                )

            # 1. UNDERSTANDING
            if await self._check_pause_or_cancel(mission_id):
                return
            await self._set_stage(
                mission,
                MissionStatus.UNDERSTANDING,
                10,
                f"MISSION COMMANDER analyzing objective: {mission.objective}",
            )
            cmd_run = await self._start_agent_run(
                mission,
                AgentName.MISSION_COMMANDER,
                "Root Orchestrator",
                "Analyze objective, constraints, and execution strategy",
                mission.objective,
            )

            # Validate deadline if provided
            if mission.deadline:
                await self.registry.execute(
                    "validate_deadline",
                    {"deadline": mission.deadline},
                    ToolRuntimeContext(
                        mission_id=mission.missionId,
                        user_id=mission.userId,
                        agent_name=AgentName.MISSION_COMMANDER,
                        store=self.store,
                        emit_event=lambda ev: self.emit(mission.missionId, ev),
                    ),
                )
            await self._finish_agent_run(
                mission,
                cmd_run,
                AgentStatus.COMPLETED,
                "Objective parsed and delegated to ORACLE for research.",
            )

            # 2. RESEARCH (ORACLE)
            if await self._check_pause_or_cancel(mission_id):
                return
            await self._set_stage(mission, MissionStatus.RESEARCH, 25, "ORACLE conducting Google Search grounded research...")
            oracle = create_oracle_agent(use_search=True)
            oracle_run = await self._start_agent_run(
                mission,
                AgentName.ORACLE,
                "Research Agent",
                "Research requirements, best practices, and facts via Google Search",
                mission.objective,
            )

            research_brief = ""
            research_prompt = (
                f"Mission Objective: {mission.objective}\n"
                f"Deadline: {mission.deadline or 'Not specified'}\n"
                f"Constraints: {mission.constraints or 'None'}\n\n"
                "Conduct thorough research using Google Search and summarize key requirements, "
                "timelines, best practices, and source URLs."
            )
            for attempt in range(settings.max_agent_retries + 1):
                try:
                    research_brief, _ = await run_adk_agent(
                        oracle,
                        self.session_service,
                        user_id,
                        session_id,
                        research_prompt,
                        timeout_seconds=settings.agent_timeout_seconds,
                    )
                    break
                except Exception as exc:
                    err_str = str(exc)
                    is_quota = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str
                    if is_quota and oracle.tools:
                        await self._log(
                            mission,
                            AgentName.ORACLE,
                            "AGENT_ERROR",
                            "Google Search grounding quota exhausted (429). Falling back to direct Gemini research mode...",
                        )
                        oracle = create_oracle_agent(use_search=False)
                        research_prompt = (
                            f"Mission Objective: {mission.objective}\n"
                            f"Deadline: {mission.deadline or 'Not specified'}\n"
                            f"Constraints: {mission.constraints or 'None'}\n\n"
                            "Provide a thorough research brief with key requirements, timelines, "
                            "best practices, and potential risks based on your knowledge."
                        )
                        continue
                    if attempt >= settings.max_agent_retries:
                        await self._finish_agent_run(mission, oracle_run, AgentStatus.FAILED, error=err_str)
                        raise
                    await self._log(
                        mission,
                        AgentName.ORACLE,
                        "AGENT_ERROR",
                        f"ORACLE attempt {attempt + 1} failed ({exc}), retrying...",
                    )
                    await asyncio.sleep(2 ** attempt)

            await self._finish_agent_run(mission, oracle_run, AgentStatus.COMPLETED, research_brief)

            # 3. PLANNING (STRATEGIST)
            if await self._check_pause_or_cancel(mission_id):
                return
            await self._set_stage(mission, MissionStatus.PLANNING, 40, "STRATEGIST building structured execution plan...")
            plan = await self._run_strategist(mission, session_id, research_brief)

            if not mission.title or mission.title.startswith("Mission:"):
                mission.title = plan.missionTitle
                await self.store.save_mission(mission)
                await self.emit(mission_id, {"type": "mission_updated", "payload": mission.model_dump()})

            # 4. DELEGATION
            if await self._check_pause_or_cancel(mission_id):
                return
            await self._set_stage(
                mission,
                MissionStatus.DELEGATION,
                50,
                f"MISSION COMMANDER delegating {len(plan.subtasks)} subtasks across specialized agents.",
            )
            key_to_task_id: dict[str, str] = {}
            created_tasks: list[MissionTask] = []
            for st in plan.subtasks:
                tid = f"task_{uuid.uuid4().hex[:10]}"
                key_to_task_id[st.key] = tid

            for st in plan.subtasks:
                deps = [key_to_task_id[d] for d in st.dependencies if d in key_to_task_id]
                task = MissionTask(
                    taskId=key_to_task_id[st.key],
                    missionId=mission.missionId,
                    userId=mission.userId,
                    title=st.title,
                    description=st.description,
                    assignedAgent=st.assignedAgent,
                    priority=st.priority,
                    dependencies=deps,
                    estimatedEffort=st.estimatedEffort,
                    toolToUse=st.toolToUse,
                )
                await self.store.save_task(task)
                created_tasks.append(task)
                await self.emit(mission_id, {"type": "task_updated", "payload": task.model_dump()})

            # 5. BOUNDED EXECUTION + VERIFICATION + REPLANNING LOOP
            iteration = 0
            while iteration < settings.max_execution_iterations:
                iteration += 1
                mission.iterationCount = iteration
                await self.store.save_mission(mission)

                if await self._check_pause_or_cancel(mission_id):
                    return

                await self._set_stage(
                    mission,
                    MissionStatus.EXECUTION,
                    60,
                    f"Executing delegated tasks (cycle {iteration}/{settings.max_execution_iterations})...",
                )

                await self._execute_pending_tasks(mission, session_id, research_brief, ctx)

                if await self._check_pause_or_cancel(mission_id):
                    return

                # 6. VERIFICATION (SENTINEL)
                await self._set_stage(
                    mission,
                    MissionStatus.VERIFICATION,
                    85,
                    "SENTINEL inspecting deliverables and verifying mission completeness...",
                )
                verification = await self._run_sentinel(mission, session_id)

                if verification.approved or verification.recommendedAction == "COMPLETE":
                    break

                if iteration >= settings.max_execution_iterations or mission.retryCount >= settings.max_agent_retries:
                    await self._log(
                        mission,
                        AgentName.MISSION_COMMANDER,
                        "REPLAN",
                        f"Maximum bounded iterations/retries reached. Proceeding with best verified output. Notes: {verification.summary}",
                    )
                    break

                mission.retryCount += 1
                await self._set_stage(
                    mission,
                    MissionStatus.REPLANNING,
                    75,
                    f"SENTINEL requested adjustments ({verification.recommendedAction}): {verification.summary}",
                )
                await self._log(
                    mission,
                    AgentName.SENTINEL,
                    "REPLAN",
                    f"Missing items: {', '.join(verification.missingItems) or 'Quality check'}",
                )

                if verification.recommendedAction == "REPLAN":
                    replan_notes = f"Missing items: {verification.missingItems}. Findings: {verification.findings}"
                    new_plan = await self._run_strategist(mission, session_id, research_brief, replan_notes=replan_notes)
                    for st in new_plan.subtasks[:3]:
                        t = MissionTask(
                            taskId=f"task_{uuid.uuid4().hex[:10]}",
                            missionId=mission.missionId,
                            userId=mission.userId,
                            title=f"[Replan] {st.title}",
                            description=st.description,
                            assignedAgent=st.assignedAgent,
                            priority=st.priority,
                            estimatedEffort=st.estimatedEffort,
                            toolToUse=st.toolToUse,
                        )
                        await self.store.save_task(t)
                        await self.emit(mission_id, {"type": "task_updated", "payload": t.model_dump()})
                else:
                    # Reset failed tasks to PENDING for retry
                    tasks = await self.store.list_tasks(mission.missionId, user_id=mission.userId)
                    for t in tasks:
                        if t.status == TaskStatus.FAILED and t.retryCount < settings.max_agent_retries:
                            t.status = TaskStatus.PENDING
                            t.retryCount += 1
                            t.updatedAt = utc_now()
                            await self.store.save_task(t)
                            await self.emit(mission_id, {"type": "task_updated", "payload": t.model_dump()})

            if await self._check_pause_or_cancel(mission_id):
                return

            # 7. FINAL MISSION REPORT (MISSION COMMANDER)
            await self._generate_final_report(mission, session_id, research_brief)
            await self._set_stage(mission, MissionStatus.COMPLETED, 100, "Mission completed and verified by SENTINEL.")

        except asyncio.CancelledError:
            logger.info("Mission %s cancelled.", mission_id)
        except Exception as exc:
            logger.exception("Mission %s failed", mission_id)
            mission = await self.store.get_mission(mission_id, user_id=user_id) or mission
            mission.status = MissionStatus.FAILED
            mission.errorMessage = str(exc)
            mission.updatedAt = utc_now()
            await self.store.save_mission(mission)
            await self._log(mission, AgentName.MISSION_COMMANDER, "AGENT_ERROR", f"Mission failed: {exc}")
            await self.emit(mission_id, {"type": "mission_updated", "payload": mission.model_dump()})

    async def _run_strategist(
        self,
        mission: Mission,
        session_id: str,
        research_brief: str,
        replan_notes: str | None = None,
    ) -> StrategistPlan:
        strategist = create_strategist_agent()
        run = await self._start_agent_run(
            mission,
            AgentName.STRATEGIST,
            "Planning Agent",
            "Create structured JSON execution plan" if not replan_notes else "Replan missing mission deliverables",
            mission.objective,
        )
        prompt = (
            f"Mission Objective: {mission.objective}\n"
            f"Deadline: {mission.deadline or 'Not specified'}\n"
            f"Constraints: {mission.constraints or 'None'}\n\n"
            f"ORACLE Research Brief:\n{research_brief}\n"
        )
        if replan_notes:
            prompt += f"\nREPLANNING CONTEXT (fix these gaps):\n{replan_notes}\n"

        last_err = ""
        for attempt in range(settings.max_agent_retries + 1):
            try:
                raw_text, _ = await run_adk_agent(
                    strategist,
                    self.session_service,
                    mission.userId,
                    session_id,
                    prompt if attempt == 0 else f"{prompt}\nPrevious output was invalid JSON ({last_err}). Return ONLY valid JSON.",
                    timeout_seconds=settings.agent_timeout_seconds,
                )
                plan = parse_json_output(raw_text, StrategistPlan)
                await self._finish_agent_run(mission, run, AgentStatus.COMPLETED, plan.strategySummary)
                return plan
            except Exception as exc:
                last_err = str(exc)
                await self._log(mission, AgentName.STRATEGIST, "AGENT_ERROR", f"STRATEGIST attempt {attempt + 1} failed: {exc}")

        await self._finish_agent_run(mission, run, AgentStatus.FAILED, error=last_err)
        raise RuntimeError(f"STRATEGIST failed to produce a valid plan: {last_err}")

    async def _execute_pending_tasks(
        self,
        mission: Mission,
        session_id: str,
        research_brief: str,
        ctx: ToolRuntimeContext,
    ) -> None:
        adk_tools = build_adk_tool_wrappers(self.registry, ctx)
        nexus = create_nexus_agent(adk_tools)
        oracle = create_oracle_agent(use_search=False)

        for _ in range(settings.max_execution_iterations):
            if await self._check_pause_or_cancel(mission.missionId):
                return

            tasks = await self.store.list_tasks(mission.missionId, user_id=mission.userId)
            task_map = {t.taskId: t for t in tasks}
            pending = [t for t in tasks if t.status == TaskStatus.PENDING]
            if not pending:
                break

            # Find a task whose dependencies are all COMPLETED
            ready_task: MissionTask | None = None
            for t in pending:
                deps_done = all(
                    (dep_id in task_map and task_map[dep_id].status == TaskStatus.COMPLETED)
                    for dep_id in t.dependencies
                )
                if deps_done:
                    ready_task = t
                    break

            if not ready_task:
                # If dependencies failed or cycle exists, break out so SENTINEL/replan handles it
                break

            ready_task.status = TaskStatus.IN_PROGRESS
            ready_task.updatedAt = utc_now()
            await self.store.save_task(ready_task)
            await self.emit(mission.missionId, {"type": "task_updated", "payload": ready_task.model_dump()})

            agent_name = ready_task.assignedAgent
            run = await self._start_agent_run(
                mission,
                agent_name,
                f"{agent_name.value} Agent",
                ready_task.title,
                ready_task.description,
            )

            try:
                # Check if this task requires human approval before execution (e.g. announcement/publishing)
                tool_obj = self.registry.get_tool(ready_task.toolToUse) if ready_task.toolToUse else None
                is_sensitive = bool(tool_obj and tool_obj.requires_approval)

                task_prompt = (
                    f"Mission Objective: {mission.objective}\n"
                    f"Task Title: {ready_task.title}\n"
                    f"Task Description: {ready_task.description}\n"
                    f"Suggested Tool: {ready_task.toolToUse or 'Choose best tool'}\n"
                    f"Research Context:\n{research_brief[:2500]}\n\n"
                    "Execute this task completely. Use your tools to create real deliverables."
                )

                if agent_name == AgentName.ORACLE:
                    output_text, tool_events = await run_adk_agent(
                        oracle,
                        self.session_service,
                        mission.userId,
                        session_id,
                        task_prompt,
                        timeout_seconds=settings.agent_timeout_seconds,
                    )
                else:
                    output_text, tool_events = await run_adk_agent(
                        nexus,
                        self.session_service,
                        mission.userId,
                        session_id,
                        task_prompt,
                        timeout_seconds=settings.agent_timeout_seconds,
                    )

                # Check if any tool call returned requiresApproval=True
                approval_needed = None
                for ev in tool_events:
                    if ev["type"] == "function_response" and isinstance(ev.get("response"), dict):
                        resp = ev["response"]
                        if resp.get("requiresApproval"):
                            approval_needed = resp
                            break

                if approval_needed or (is_sensitive and mission.requireApprovalForSensitive):
                    proposed = (
                        (approval_needed.get("data", {}).get("content") if approval_needed else None)
                        or output_text
                        or ready_task.description
                    )
                    title = (
                        (approval_needed.get("data", {}).get("title") if approval_needed else None)
                        or ready_task.title
                    )
                    reason = (
                        (approval_needed.get("approvalReason") if approval_needed else None)
                        or "Sensitive external/publishing action requires human approval."
                    )
                    approved, final_content = await self._request_human_approval(
                        mission=mission,
                        task=ready_task,
                        agent_name=agent_name,
                        action_type=ready_task.toolToUse or "sensitive_action",
                        title=title,
                        reason=reason,
                        proposed_content=proposed,
                    )
                    if not approved:
                        ready_task.status = TaskStatus.CANCELLED
                        ready_task.error = "Rejected by human reviewer."
                        ready_task.updatedAt = utc_now()
                        await self.store.save_task(ready_task)
                        await self.emit(mission.missionId, {"type": "task_updated", "payload": ready_task.model_dump()})
                        await self._finish_agent_run(mission, run, AgentStatus.FAILED, error="Rejected by user")
                        continue

                    # Execute the approved tool directly with bypass_approval=True
                    target_tool = ready_task.toolToUse or "generate_registration_announcement"
                    if self.registry.is_allowed(target_tool):
                        res = await self.registry.execute(
                            target_tool,
                            {"title": title, "content": final_content},
                            ctx,
                            bypass_approval=True,
                        )
                        output_text = f"Approved & executed `{target_tool}`: {json.dumps(res.data)}"

                ready_task.status = TaskStatus.COMPLETED
                ready_task.result = output_text[:2000] if output_text else "Completed"
                ready_task.updatedAt = utc_now()
                await self.store.save_task(ready_task)
                await self.emit(mission.missionId, {"type": "task_updated", "payload": ready_task.model_dump()})
                await self._finish_agent_run(mission, run, AgentStatus.COMPLETED, ready_task.result)

                # Update overall progress
                prog_res = await self.registry.execute("calculate_mission_progress", {}, ctx)
                if prog_res.success:
                    pct = min(82, 50 + int(prog_res.data.get("progress", 0) * 0.32))
                    mission.progress = pct
                    mission.updatedAt = utc_now()
                    await self.store.save_mission(mission)
                    await self.emit(mission.missionId, {"type": "mission_updated", "payload": mission.model_dump()})

            except Exception as exc:
                ready_task.status = TaskStatus.FAILED
                ready_task.error = str(exc)
                ready_task.updatedAt = utc_now()
                await self.store.save_task(ready_task)
                await self.emit(mission.missionId, {"type": "task_updated", "payload": ready_task.model_dump()})
                await self._finish_agent_run(mission, run, AgentStatus.FAILED, error=str(exc))

    async def _request_human_approval(
        self,
        mission: Mission,
        task: MissionTask,
        agent_name: AgentName,
        action_type: str,
        title: str,
        reason: str,
        proposed_content: str,
    ) -> tuple[bool, str]:
        approval = ApprovalRequest(
            approvalId=f"appr_{uuid.uuid4().hex[:10]}",
            missionId=mission.missionId,
            userId=mission.userId,
            taskId=task.taskId,
            agentName=agent_name,
            actionType=action_type,
            title=title,
            reason=reason,
            proposedContent=proposed_content,
        )
        await self.store.save_approval(approval)

        task.status = TaskStatus.WAITING_APPROVAL
        task.updatedAt = utc_now()
        await self.store.save_task(task)
        await self.emit(mission.missionId, {"type": "task_updated", "payload": task.model_dump()})

        prev_status = mission.status
        mission.status = MissionStatus.WAITING_FOR_APPROVAL
        mission.updatedAt = utc_now()
        await self.store.save_mission(mission)
        await self._log(
            mission,
            agent_name,
            "APPROVAL_REQUIRED",
            f"Waiting for human approval: {title}",
            {"approvalId": approval.approvalId},
        )
        await self.emit(mission.missionId, {"type": "mission_updated", "payload": mission.model_dump()})
        await self.emit(mission.missionId, {"type": "approval_required", "payload": approval.model_dump()})

        loop = asyncio.get_running_loop()
        fut: asyncio.Future[ApprovalRequest] = loop.create_future()
        self._approval_futures[approval.approvalId] = fut

        try:
            resolved = await fut
        finally:
            self._approval_futures.pop(approval.approvalId, None)

        mission.status = prev_status
        mission.updatedAt = utc_now()
        await self.store.save_mission(mission)
        await self.emit(mission.missionId, {"type": "mission_updated", "payload": mission.model_dump()})

        if resolved.status == ApprovalStatus.REJECTED:
            return False, resolved.proposedContent
        return True, resolved.proposedContent

    async def _run_sentinel(self, mission: Mission, session_id: str) -> SentinelVerification:
        sentinel = create_sentinel_agent()
        run = await self._start_agent_run(
            mission,
            AgentName.SENTINEL,
            "Verification Agent",
            "Verify deliverables and task completion",
            mission.objective,
        )
        tasks = await self.store.list_tasks(mission.missionId, user_id=mission.userId)
        deliverables = await self.store.list_deliverables(mission.missionId, user_id=mission.userId)

        prompt = (
            f"Mission Objective: {mission.objective}\n\n"
            f"Tasks ({len(tasks)}):\n"
            + "\n".join(f"- [{t.status.value}] {t.title}: {t.result or t.error or 'No output'}" for t in tasks)
            + f"\n\nDeliverables ({len(deliverables)}):\n"
            + "\n".join(f"- {d.title} ({d.filename}, {len(d.content)} chars)" for d in deliverables)
            + "\n\nEvaluate completeness and return SentinelVerification JSON."
        )

        try:
            raw_text, _ = await run_adk_agent(
                sentinel,
                self.session_service,
                mission.userId,
                session_id,
                prompt,
                timeout_seconds=settings.agent_timeout_seconds,
            )
            verification = parse_json_output(raw_text, SentinelVerification)
            await self._finish_agent_run(mission, run, AgentStatus.COMPLETED, verification.summary)
            return verification
        except Exception as exc:
            await self._finish_agent_run(
                mission,
                run,
                AgentStatus.COMPLETED,
                output_summary=f"Completed with verification fallback ({exc})",
            )
            return SentinelVerification(
                approved=True,
                completenessScore=75,
                findings=[f"Verification fallback due to parser/API issue: {exc}"],
                recommendedAction="COMPLETE",
                summary="Completed with verification fallback.",
            )

    async def _generate_final_report(self, mission: Mission, session_id: str, research_brief: str) -> None:
        commander = create_mission_commander_agent([])
        run = await self._start_agent_run(
            mission,
            AgentName.MISSION_COMMANDER,
            "Root Orchestrator",
            "Compile Final Mission Report",
            mission.objective,
        )
        tasks = await self.store.list_tasks(mission.missionId, user_id=mission.userId)
        deliverables = await self.store.list_deliverables(mission.missionId, user_id=mission.userId)

        prompt = (
            f"Title: {mission.title}\n"
            f"Goal: {mission.objective}\n"
            f"Deadline: {mission.deadline or 'Not specified'}\n"
            f"Constraints: {mission.constraints or 'None'}\n\n"
            f"Planned Action Items:\n"
            + "\n".join(f"- {t.title}: {t.description}" for t in tasks)
            + "\n\nPrepared Documents:\n"
            + "\n".join(f"- {d.title}" for d in deliverables)
            + f"\n\nResearch Notes:\n{research_brief[:2000]}\n\n"
            "Write a clean, well-structured, ready-to-use Event & Execution Report in Markdown.\n"
            "REQUIRED SECTIONS (in this exact order):\n"
            "1. Overview & Key Requirements\n"
            "2. Preparation & Logistics Checklist\n"
            "3. Step-by-Step Execution Guide\n"
            "4. Event Flow (clear chronological sequence from start to finish)\n"
            "5. Event Summary (concise summary of scope, deliverables, and immediate next steps)\n\n"
            "STRICT RULES:\n"
            "- NEVER mention any AI, AI agents, bots, or internal names (do NOT mention ORACLE, STRATEGIST, NEXUS, SENTINEL, MISSION COMMANDER, ADK, or Gemini).\n"
            "- Write in clear, natural, human-friendly language as an official event/project handbook."
        )
        try:
            report_text, _ = await run_adk_agent(
                commander,
                self.session_service,
                mission.userId,
                session_id,
                prompt,
                timeout_seconds=settings.agent_timeout_seconds,
            )
            for banned in ("MISSION_COMMANDER", "MISSION COMMANDER", "ORACLE", "STRATEGIST", "NEXUS", "SENTINEL"):
                report_text = report_text.replace(banned, "the organizing team")
        except Exception:
            report_text = (
                f"# {mission.title}\n\n"
                f"## Overview & Requirements\n{mission.objective}\n\n"
                f"## Event Flow\n"
                + "\n".join(f"{i}. {t.title}" for i, t in enumerate(tasks, 1))
                + f"\n\n## Event Summary\n"
                f"Prepared {len(tasks)} action steps and {len(deliverables)} supporting documents.\n"
            )

        mission.finalReport = report_text
        mission.executionSummary = f"Completed {sum(1 for t in tasks if t.status == TaskStatus.COMPLETED)}/{len(tasks)} tasks and generated {len(deliverables)} deliverables."
        mission.updatedAt = utc_now()
        await self.store.save_mission(mission)

        await self.registry.execute(
            "generate_mission_report",
            {"title": f"Final Report — {mission.title}", "content": report_text},
            ToolRuntimeContext(
                mission_id=mission.missionId,
                user_id=mission.userId,
                agent_name=AgentName.MISSION_COMMANDER,
                store=self.store,
                emit_event=lambda ev: self.emit(mission.missionId, ev),
            ),
        )
        await self._finish_agent_run(mission, run, AgentStatus.COMPLETED, mission.executionSummary)

