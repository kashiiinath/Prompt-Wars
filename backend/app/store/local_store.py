from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from app.models import (
    ActivityLog,
    AgentRun,
    ApprovalRequest,
    Deliverable,
    Mission,
    MissionTask,
)
from app.store.base import PersistenceStore


class LocalJsonStore(PersistenceStore):
    """Thread/async-safe local JSON store used when Firestore credentials are not configured."""

    def __init__(self, data_dir: str | Path = ".local_data") -> None:
        self._dir = Path(data_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._file = self._dir / "mission_x_store.json"
        self._lock = asyncio.Lock()
        self._state: dict[str, dict[str, Any]] = {
            "users": {},
            "missions": {},
            "mission_tasks": {},
            "agent_runs": {},
            "activity_logs": {},
            "approvals": {},
            "deliverables": {},
        }
        self._load()

    @property
    def backend_name(self) -> str:
        return "local_json"

    def _load(self) -> None:
        if self._file.exists():
            try:
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                for k in self._state:
                    if isinstance(raw.get(k), dict):
                        self._state[k] = raw[k]
            except Exception:
                pass

    def _flush(self) -> None:
        self._file.write_text(json.dumps(self._state, indent=2), encoding="utf-8")

    async def upsert_user(self, user_id: str, data: dict[str, Any]) -> None:
        async with self._lock:
            existing = self._state["users"].get(user_id, {})
            existing.update(data)
            self._state["users"][user_id] = existing
            self._flush()

    async def save_mission(self, mission: Mission) -> Mission:
        async with self._lock:
            self._state["missions"][mission.missionId] = mission.model_dump()
            self._flush()
            return mission

    async def get_mission(self, mission_id: str, user_id: str | None = None) -> Mission | None:
        raw = self._state["missions"].get(mission_id)
        if not raw:
            return None
        m = Mission(**raw)
        if user_id is not None and m.userId != user_id:
            return None
        return m

    async def list_missions(self, user_id: str) -> list[Mission]:
        items = [
            Mission(**v)
            for v in self._state["missions"].values()
            if v.get("userId") == user_id
        ]
        items.sort(key=lambda m: m.createdAt, reverse=True)
        return items

    async def delete_mission(self, mission_id: str, user_id: str) -> bool:
        async with self._lock:
            raw = self._state["missions"].get(mission_id)
            if not raw or raw.get("userId") != user_id:
                return False
            del self._state["missions"][mission_id]
            for coll in ("mission_tasks", "agent_runs", "activity_logs", "approvals", "deliverables"):
                to_del = [k for k, v in self._state[coll].items() if v.get("missionId") == mission_id]
                for k in to_del:
                    del self._state[coll][k]
            self._flush()
            return True

    async def save_task(self, task: MissionTask) -> MissionTask:
        async with self._lock:
            self._state["mission_tasks"][task.taskId] = task.model_dump()
            self._flush()
            return task

    async def get_task(self, task_id: str) -> MissionTask | None:
        raw = self._state["mission_tasks"].get(task_id)
        return MissionTask(**raw) if raw else None

    async def list_tasks(self, mission_id: str, user_id: str | None = None) -> list[MissionTask]:
        items = [
            MissionTask(**v)
            for v in self._state["mission_tasks"].values()
            if v.get("missionId") == mission_id and (user_id is None or v.get("userId") == user_id)
        ]
        items.sort(key=lambda t: t.createdAt)
        return items

    async def save_agent_run(self, run: AgentRun) -> AgentRun:
        async with self._lock:
            self._state["agent_runs"][run.agentRunId] = run.model_dump()
            self._flush()
            return run

    async def list_agent_runs(self, mission_id: str | None = None, user_id: str | None = None) -> list[AgentRun]:
        items = [
            AgentRun(**v)
            for v in self._state["agent_runs"].values()
            if (mission_id is None or v.get("missionId") == mission_id)
            and (user_id is None or v.get("userId") == user_id)
        ]
        items.sort(key=lambda r: r.startedAt, reverse=True)
        return items

    async def append_activity(self, log: ActivityLog) -> ActivityLog:
        async with self._lock:
            self._state["activity_logs"][log.logId] = log.model_dump()
            self._flush()
            return log

    async def list_activities(self, mission_id: str | None = None, user_id: str | None = None, limit: int = 200) -> list[ActivityLog]:
        items = [
            ActivityLog(**v)
            for v in self._state["activity_logs"].values()
            if (mission_id is None or v.get("missionId") == mission_id)
            and (user_id is None or v.get("userId") == user_id)
        ]
        items.sort(key=lambda a: a.timestamp)
        return items[-limit:]

    async def save_approval(self, approval: ApprovalRequest) -> ApprovalRequest:
        async with self._lock:
            self._state["approvals"][approval.approvalId] = approval.model_dump()
            self._flush()
            return approval

    async def get_approval(self, approval_id: str) -> ApprovalRequest | None:
        raw = self._state["approvals"].get(approval_id)
        return ApprovalRequest(**raw) if raw else None

    async def list_approvals(self, mission_id: str | None = None, user_id: str | None = None) -> list[ApprovalRequest]:
        items = [
            ApprovalRequest(**v)
            for v in self._state["approvals"].values()
            if (mission_id is None or v.get("missionId") == mission_id)
            and (user_id is None or v.get("userId") == user_id)
        ]
        items.sort(key=lambda a: a.createdAt, reverse=True)
        return items

    async def save_deliverable(self, deliverable: Deliverable) -> Deliverable:
        async with self._lock:
            self._state["deliverables"][deliverable.deliverableId] = deliverable.model_dump()
            self._flush()
            return deliverable

    async def get_deliverable(self, deliverable_id: str, user_id: str | None = None) -> Deliverable | None:
        raw = self._state["deliverables"].get(deliverable_id)
        if not raw:
            return None
        d = Deliverable(**raw)
        if user_id is not None and d.userId != user_id:
            return None
        return d

    async def list_deliverables(self, mission_id: str | None = None, user_id: str | None = None) -> list[Deliverable]:
        items = [
            Deliverable(**v)
            for v in self._state["deliverables"].values()
            if (mission_id is None or v.get("missionId") == mission_id)
            and (user_id is None or v.get("userId") == user_id)
        ]
        items.sort(key=lambda d: d.createdAt, reverse=True)
        return items

