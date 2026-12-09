from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.models import (
    ActivityLog,
    AgentRun,
    ApprovalRequest,
    Deliverable,
    Mission,
    MissionTask,
)


class PersistenceStore(ABC):
    """Abstract persistence interface supporting Firestore and local JSON fallback."""

    @property
    @abstractmethod
    def backend_name(self) -> str:
        ...

    # Users
    @abstractmethod
    async def upsert_user(self, user_id: str, data: dict[str, Any]) -> None:
        ...

    # Missions
    @abstractmethod
    async def save_mission(self, mission: Mission) -> Mission:
        ...

    @abstractmethod
    async def get_mission(self, mission_id: str, user_id: str | None = None) -> Mission | None:
        ...

    @abstractmethod
    async def list_missions(self, user_id: str) -> list[Mission]:
        ...

    @abstractmethod
    async def delete_mission(self, mission_id: str, user_id: str) -> bool:
        ...

    # Tasks
    @abstractmethod
    async def save_task(self, task: MissionTask) -> MissionTask:
        ...

    @abstractmethod
    async def get_task(self, task_id: str) -> MissionTask | None:
        ...

    @abstractmethod
    async def list_tasks(self, mission_id: str, user_id: str | None = None) -> list[MissionTask]:
        ...

    # Agent Runs
    @abstractmethod
    async def save_agent_run(self, run: AgentRun) -> AgentRun:
        ...

    @abstractmethod
    async def list_agent_runs(self, mission_id: str | None = None, user_id: str | None = None) -> list[AgentRun]:
        ...

    # Activity Logs
    @abstractmethod
    async def append_activity(self, log: ActivityLog) -> ActivityLog:
        ...

    @abstractmethod
    async def list_activities(self, mission_id: str | None = None, user_id: str | None = None, limit: int = 200) -> list[ActivityLog]:
        ...

    # Approvals
    @abstractmethod
    async def save_approval(self, approval: ApprovalRequest) -> ApprovalRequest:
        ...

    @abstractmethod
    async def get_approval(self, approval_id: str) -> ApprovalRequest | None:
        ...

    @abstractmethod
    async def list_approvals(self, mission_id: str | None = None, user_id: str | None = None) -> list[ApprovalRequest]:
        ...

    # Deliverables
    @abstractmethod
    async def save_deliverable(self, deliverable: Deliverable) -> Deliverable:
        ...

    @abstractmethod
    async def get_deliverable(self, deliverable_id: str, user_id: str | None = None) -> Deliverable | None:
        ...

    @abstractmethod
    async def list_deliverables(self, mission_id: str | None = None, user_id: str | None = None) -> list[Deliverable]:
        ...

