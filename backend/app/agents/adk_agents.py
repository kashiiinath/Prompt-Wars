from __future__ import annotations

import asyncio
import json
import os
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import google_search
from google.genai import types

from app.config import settings
from app.models import SentinelVerification, StrategistPlan
from app.tools import ToolRegistry, ToolRuntimeContext


def ensure_google_api_key() -> None:
    if settings.is_gemini_configured:
        os.environ["GOOGLE_API_KEY"] = settings.google_api_key


def build_adk_tool_wrappers(registry: ToolRegistry, ctx: ToolRuntimeContext) -> list[Any]:
    """
    Create ADK-compatible Python callable tools that delegate to the allowlisted
    ToolRegistry with schema validation, logging, and approval checks.
    """

    async def create_task(
        title: str,
        description: str,
        assigned_agent: str = "NEXUS",
        priority: str = "MEDIUM",
        estimated_effort: str = "1h",
    ) -> dict[str, Any]:
        """Create a new subtask in the mission task board."""
        res = await registry.execute(
            "create_task",
            {
                "title": title,
                "description": description,
                "assigned_agent": assigned_agent,
                "priority": priority,
                "estimated_effort": estimated_effort,
            },
            ctx,
        )
        return res.model_dump()

    async def generate_markdown_document(title: str, content: str, filename: str = "") -> dict[str, Any]:
        """Generate and save a Markdown document deliverable."""
        res = await registry.execute(
            "generate_markdown_document",
            {"title": title, "content": content, "filename": filename or None},
            ctx,
        )
        return res.model_dump()

    async def generate_event_schedule(title: str, content: str, filename: str = "") -> dict[str, Any]:
        """Generate and save a structured event schedule deliverable."""
        res = await registry.execute(
            "generate_event_schedule",
            {"title": title, "content": content, "filename": filename or None},
            ctx,
        )
        return res.model_dump()

    async def generate_checklist(title: str, content: str, filename: str = "") -> dict[str, Any]:
        """Generate and save an operational checklist deliverable."""
        res = await registry.execute(
            "generate_checklist",
            {"title": title, "content": content, "filename": filename or None},
            ctx,
        )
        return res.model_dump()

    async def generate_registration_announcement(title: str, content: str, filename: str = "") -> dict[str, Any]:
        """Draft a public registration announcement. Subject to human approval if enabled."""
        res = await registry.execute(
            "generate_registration_announcement",
            {"title": title, "content": content, "filename": filename or None},
            ctx,
        )
        return res.model_dump()

    async def calculate_dates(days_offset: int = 7, start_date: str = "") -> dict[str, Any]:
        """Calculate target dates and daily milestones."""
        res = await registry.execute(
            "calculate_dates",
            {"days_offset": days_offset, "start_date": start_date or None},
            ctx,
        )
        return res.model_dump()

    async def calculate_mission_progress() -> dict[str, Any]:
        """Calculate current mission completion percentage from stored tasks."""
        res = await registry.execute("calculate_mission_progress", {}, ctx)
        return res.model_dump()

    return [
        create_task,
        generate_markdown_document,
        generate_event_schedule,
        generate_checklist,
        generate_registration_announcement,
        calculate_dates,
        calculate_mission_progress,
    ]


def create_oracle_agent(use_search: bool = True) -> LlmAgent:
    return LlmAgent(
        name="ORACLE",
        model=settings.gemini_model,
        description="Research Agent that uses Google Search grounding to gather facts, best practices, and source links.",
        instruction=(
            "You are ORACLE, the Research Agent of MISSION X.\n"
            "Your job is to research the user's mission objective thoroughly"
            + (" using Google Search.\n" if use_search else ".\n")
            + "Extract concrete facts, benchmarks, requirements, timelines, and potential risks.\n"
            "Identify any missing information or assumptions.\n"
            "Return a clear, well-structured research brief with bulleted findings and source references."
        ),
        tools=[google_search] if use_search else [],
        output_key="research_brief",
    )


def create_strategist_agent() -> LlmAgent:
    return LlmAgent(
        name="STRATEGIST",
        model=settings.gemini_model,
        description="Planning Agent that transforms objectives and research into a structured JSON execution plan.",
        instruction=(
            "You are STRATEGIST, the Planning Agent of MISSION X.\n"
            "Analyze the mission objective, constraints, deadline, and research findings.\n"
            "Break the mission into 4 to 7 concrete, actionable subtasks.\n"
            "Rules for subtasks:\n"
            "- Give each subtask a short unique `key` (e.g., 'T1', 'T2', ...).\n"
            "- Assign most execution/deliverable tasks to 'NEXUS', research tasks to 'ORACLE', and verification tasks to 'SENTINEL'.\n"
            "- Set `dependencies` using the `key` values of prerequisite tasks (keep DAG acyclic!).\n"
            "- Choose `toolToUse` from: 'generate_event_schedule', 'generate_checklist', "
            "'generate_registration_announcement', 'generate_markdown_document', 'calculate_dates', 'google_search_research'.\n"
            "- Set `requiresApproval` to true ONLY for sensitive external/public actions like registration announcements or publishing content.\n"
            "Return valid JSON matching the StrategistPlan schema."
        ),
        output_schema=StrategistPlan,
        output_key="execution_plan",
    )


def create_nexus_agent(adk_tools: list[Any]) -> LlmAgent:
    return LlmAgent(
        name="NEXUS",
        model=settings.gemini_model,
        description="Execution Agent that runs allowlisted tools and produces real deliverables.",
        instruction=(
            "You are NEXUS, the Execution Agent of MISSION X.\n"
            "Execute the assigned task thoroughly using the provided tools.\n"
            "When creating documents, schedules, checklists, or announcements, ALWAYS call the appropriate "
            "document generation tool with rich, detailed, ready-to-use Markdown content.\n"
            "Never claim an action succeeded unless the tool actually returned success=True.\n"
            "If a tool returns requiresApproval=True, report that human approval is required and stop."
        ),
        tools=adk_tools,
        output_key="execution_results",
    )


def create_sentinel_agent() -> LlmAgent:
    return LlmAgent(
        name="SENTINEL",
        model=settings.gemini_model,
        description="Verification Agent that audits deliverables and task results for completeness.",
        instruction=(
            "You are SENTINEL, the Verification Agent of MISSION X.\n"
            "Inspect the mission objective, all completed/failed tasks, and all generated deliverables.\n"
            "Verify whether the objective has been genuinely achieved with high quality.\n"
            "If critical deliverables are missing or tasks failed, set approved=False and "
            "recommendedAction='RETRY_TASKS' or 'REPLAN'.\n"
            "Otherwise set approved=True and recommendedAction='COMPLETE'.\n"
            "Return valid JSON matching the SentinelVerification schema."
        ),
        output_schema=SentinelVerification,
        output_key="verification_report",
    )


def create_mission_commander_agent(sub_agents: list[LlmAgent]) -> LlmAgent:
    return LlmAgent(
        name="MISSION_COMMANDER",
        model=settings.gemini_model,
        description="Root Orchestrator that coordinates ORACLE, STRATEGIST, NEXUS, and SENTINEL.",
        instruction=(
            "You are MISSION COMMANDER, the Root Orchestrator of MISSION X.\n"
            "Coordinate specialized agents, synthesize their verified outputs, and produce a concise, "
            "executive-ready Final Mission Report in Markdown summarizing what was accomplished, "
            "key deliverables created, and next steps."
        ),
        sub_agents=sub_agents,
        output_key="final_mission_report",
    )


async def run_adk_agent(
    agent: LlmAgent,
    session_service: InMemorySessionService,
    user_id: str,
    session_id: str,
    prompt: str,
    timeout_seconds: int = 90,
) -> tuple[str, list[dict[str, Any]]]:
    """
    Execute an ADK LlmAgent via ADK Runner and InMemorySessionService with bounded timeout.
    Returns (final_text, tool_events).
    """
    ensure_google_api_key()
    if not settings.is_gemini_configured:
        raise RuntimeError("GOOGLE_API_KEY is not configured.")

    runner = Runner(
        app_name="mission_x",
        agent=agent,
        session_service=session_service,
        auto_create_session=True,
    )

    content = types.Content(
        role="user",
        parts=[types.Part.from_text(text=prompt)],
    )

    final_text_parts: list[str] = []
    tool_events: list[dict[str, Any]] = []

    async def _consume() -> None:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=content,
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if getattr(part, "text", None):
                        final_text_parts.append(part.text)
                    if getattr(part, "function_call", None):
                        fc = part.function_call
                        tool_events.append(
                            {
                                "type": "function_call",
                                "name": fc.name,
                                "args": dict(fc.args) if fc.args else {},
                            }
                        )
                    if getattr(part, "function_response", None):
                        fr = part.function_response
                        tool_events.append(
                            {
                                "type": "function_response",
                                "name": fr.name,
                                "response": fr.response,
                            }
                        )

    await asyncio.wait_for(_consume(), timeout=timeout_seconds)
    return "\n".join(final_text_parts).strip(), tool_events


def parse_json_output(raw_text: str, schema_cls: type[Any]) -> Any:
    """Parse structured JSON output from an ADK agent, stripping markdown fences if present."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    data = json.loads(cleaned)
    return schema_cls(**data)

