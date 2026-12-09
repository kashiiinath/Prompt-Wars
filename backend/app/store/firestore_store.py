from __future__ import annotations

import asyncio
from typing import Any

from firebase_admin import firestore

from app.models import (
    ActivityLog,
    AgentRun,
    ApprovalRequest,
    Deliverable,
    Mission,
    MissionTask,
)
from app.store.base import PersistenceStore


class FirestoreStore(PersistenceStore):
    """Cloud Firestore persistence backed by Firebase Admin SDK."""

    def __init__(self) -> None:
        self._db = firestore.client()

    @property
    def backend_name(self) -> str:
        return "firestore"

    async def _run(self, fn, *args, **kwargs):
        return await asyncio.to_thread(fn, *args, **kwargs)

    async def upsert_user(self, user_id: str, data: dict[str, Any]) -> None:
        await self._run(
            lambda: self._db.collection("users").document(user_id).set(data, merge=True)
        )

    async def save_mission(self, mission: Mission) -> Mission:
        await self._run(
            lambda: self._db.collection("missions")
            .document(mission.missionId)
            .set(mission.model_dump())
        )
        return mission

    async def get_mission(self, mission_id: str, user_id: str | None = None) -> Mission | None:
        doc = await self._run(
            lambda: self._db.collection("missions").document(mission_id).get()
        )
        if not doc.exists:
            return None
        m = Mission(**doc.to_dict())
        if user_id is not None and m.userId != user_id:
            return None
        return m

    async def list_missions(self, user_id: str) -> list[Mission]:
        def _query():
            docs = self._db.collection("missions").where("userId", "==", user_id).stream()
            return [Mission(**d.to_dict()) for d in docs]

        items = await self._run(_query)
        items.sort(key=lambda m: m.createdAt, reverse=True)
        return items

    async def delete_mission(self, mission_id: str, user_id: str) -> bool:
        mission = await self.get_mission(mission_id, user_id=user_id)
        if not mission:
            return False

        def _delete_all():
            self._db.collection("missions").document(mission_id).delete()
            for coll in ("mission_tasks", "agent_runs", "activity_logs", "approvals", "deliverables"):
                docs = self._db.collection(coll).where("missionId", "==", mission_id).stream()
                for d in docs:
                    d.reference.delete()

        await self._run(_delete_all)
        return True

    async def save_task(self, task: MissionTask) -> MissionTask:
        await self._run(
            lambda: self._db.collection("mission_tasks")
            .document(task.taskId)
            .set(task.model_dump())
        )
        return task

    async def get_task(self, task_id: str) -> MissionTask | None:
        doc = await self._run(
            lambda: self._db.collection("mission_tasks").document(task_id).get()
        )
        return MissionTask(**doc.to_dict()) if doc.exists else None

    async def list_tasks(self, mission_id: str, user_id: str | None = None) -> list[MissionTask]:
        def _query():
            q = self._db.collection("mission_tasks").where("missionId", "==", mission_id)
            if user_id is not None:
                q = q.where("userId", "==", user_id)
            return [MissionTask(**d.to_dict()) for d in q.stream()]

        items = await self._run(_query)
        items.sort(key=lambda t: t.createdAt)
        return items

    async def save_agent_run(self, run: AgentRun) -> AgentRun:
        await self._run(
            lambda: self._db.collection("agent_runs")
            .document(run.agentRunId)
            .set(run.model_dump())
        )
        return run

    async def list_agent_runs(self, mission_id: str | None = None, user_id: str | None = None) -> list[AgentRun]:
        def _query():
            q = self._db.collection("agent_runs")
            if mission_id is not None:
                q = q.where("missionId", "==", mission_id)
            if user_id is not None:
                q = q.where("userId", "==", user_id)
            return [AgentRun(**d.to_dict()) for d in q.stream()]

        items = await self._run(_query)
        items.sort(key=lambda r: r.startedAt, reverse=True)
        return items

    async def append_activity(self, log: ActivityLog) -> ActivityLog:
        await self._run(
            lambda: self._db.collection("activity_logs")
            .document(log.logId)
            .set(log.model_dump())
        )
        return log

    async def list_activities(self, mission_id: str | None = None, user_id: str | None = None, limit: int = 200) -> list[ActivityLog]:
        def _query():
            q = self._db.collection("activity_logs")
            if mission_id is not None:
                q = q.where("missionId", "==", mission_id)
            if user_id is not None:
                q = q.where("userId", "==", user_id)
            return [ActivityLog(**d.to_dict()) for d in q.stream()]

        items = await self._run(_query)
        items.sort(key=lambda a: a.timestamp)
        return items[-limit:]

    async def save_approval(self, approval: ApprovalRequest) -> ApprovalRequest:
        await self._run(
            lambda: self._db.collection("approvals")
            .document(approval.approvalId)
            .set(approval.model_dump())
        )
        return approval

    async def get_approval(self, approval_id: str) -> ApprovalRequest | None:
        doc = await self._run(
            lambda: self._db.collection("approvals").document(approval_id).get()
        )
        return ApprovalRequest(**doc.to_dict()) if doc.exists else None

    async def list_approvals(self, mission_id: str | None = None, user_id: str | None = None) -> list[ApprovalRequest]:
        def _query():
            q = self._db.collection("approvals")
            if mission_id is not None:
                q = q.where("missionId", "==", mission_id)
            if user_id is not None:
                q = q.where("userId", "==", user_id)
            return [ApprovalRequest(**d.to_dict()) for d in q.stream()]

        items = await self._run(_query)
        items.sort(key=lambda a: a.createdAt, reverse=True)
        return items

    async def save_deliverable(self, deliverable: Deliverable) -> Deliverable:
        await self._run(
            lambda: self._db.collection("deliverables")
            .document(deliverable.deliverableId)
            .set(deliverable.model_dump())
        )
        return deliverable

    async def get_deliverable(self, deliverable_id: str, user_id: str | None = None) -> Deliverable | None:
        doc = await self._run(
            lambda: self._db.collection("deliverables").document(deliverable_id).get()
        )
        if not doc.exists:
            return None
        d = Deliverable(**doc.to_dict())
        if user_id is not None and d.userId != user_id:
            return None
        return d

    async def list_deliverables(self, mission_id: str | None = None, user_id: str | None = None) -> list[Deliverable]:
        def _query():
            q = self._db.collection("deliverables")
            if mission_id is not None:
                q = q.where("missionId", "==", mission_id)
            if user_id is not None:
                q = q.where("userId", "==", user_id)
            return [Deliverable(**d.to_dict()) for d in q.stream()]

        items = await self._run(_query)
        items.sort(key=lambda d: d.createdAt, reverse=True)
        return items

