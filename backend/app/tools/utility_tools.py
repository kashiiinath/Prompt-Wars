from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from pydantic import BaseModel, Field

from app.models import TaskStatus
from app.tools.registry import RegisteredTool, ToolRegistry, ToolRuntimeContext


class CalculateDatesInput(BaseModel):
    start_date: str | None = Field(default=None, description="ISO date YYYY-MM-DD, defaults to today UTC")
    days_offset: int = Field(default=7, ge=-365, le=3650)


class ValidateDeadlineInput(BaseModel):
    deadline: str = Field(..., description="ISO date YYYY-MM-DD or ISO datetime")


class CalculateProgressInput(BaseModel):
    mission_id: str | None = None


class ValidateTaskStatusInput(BaseModel):
    current_status: TaskStatus
    target_status: TaskStatus


async def _calculate_dates(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    start_str = args.get("start_date")
    if start_str:
        start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
    else:
        start_dt = datetime.now(timezone.utc)
    offset = int(args["days_offset"])
    target_dt = start_dt + timedelta(days=offset)
    milestones = [
        {
            "day": i + 1,
            "date": (start_dt + timedelta(days=i)).date().isoformat(),
        }
        for i in range(min(max(offset, 1), 30))
    ]
    return {
        "start_date": start_dt.date().isoformat(),
        "target_date": target_dt.date().isoformat(),
        "days_offset": offset,
        "milestones": milestones,
    }


async def _validate_deadline(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    raw = args["deadline"].strip()
    dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    delta_days = (dt - now).total_seconds() / 86400.0
    return {
        "deadline": dt.isoformat(),
        "is_future": dt > now,
        "days_remaining": round(delta_days, 2),
    }


async def _calculate_mission_progress(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    mid = args.get("mission_id") or ctx.mission_id
    tasks = await ctx.store.list_tasks(mid, user_id=ctx.user_id)
    if not tasks:
        return {"mission_id": mid, "total": 0, "completed": 0, "progress": 0}
    completed = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED)
    failed = sum(1 for t in tasks if t.status == TaskStatus.FAILED)
    progress = round((completed / len(tasks)) * 100)
    return {
        "mission_id": mid,
        "total": len(tasks),
        "completed": completed,
        "failed": failed,
        "progress": progress,
    }


_VALID_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.PENDING: {TaskStatus.IN_PROGRESS, TaskStatus.WAITING_APPROVAL, TaskStatus.CANCELLED},
    TaskStatus.IN_PROGRESS: {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.WAITING_APPROVAL, TaskStatus.CANCELLED},
    TaskStatus.WAITING_APPROVAL: {TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED},
    TaskStatus.FAILED: {TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED},
    TaskStatus.COMPLETED: {TaskStatus.COMPLETED},
    TaskStatus.CANCELLED: {TaskStatus.CANCELLED},
}


async def _validate_task_status(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    cur = TaskStatus(args["current_status"])
    nxt = TaskStatus(args["target_status"])
    valid = nxt in _VALID_TRANSITIONS.get(cur, set())
    return {"current_status": cur.value, "target_status": nxt.value, "valid": valid}


def register_utility_tools(registry: ToolRegistry) -> None:
    registry.register(
        RegisteredTool(
            name="calculate_dates",
            description="Calculate target dates and daily milestones from a start date and day offset.",
            category="utility",
            input_schema=CalculateDatesInput,
            handler=_calculate_dates,
        )
    )
    registry.register(
        RegisteredTool(
            name="validate_deadline",
            description="Validate an ISO deadline date and compute remaining days.",
            category="utility",
            input_schema=ValidateDeadlineInput,
            handler=_validate_deadline,
        )
    )
    registry.register(
        RegisteredTool(
            name="calculate_mission_progress",
            description="Compute real mission completion percentage from stored task statuses.",
            category="utility",
            input_schema=CalculateProgressInput,
            handler=_calculate_mission_progress,
        )
    )
    registry.register(
        RegisteredTool(
            name="validate_task_status",
            description="Validate whether a task status transition is permitted.",
            category="utility",
            input_schema=ValidateTaskStatusInput,
            handler=_validate_task_status,
        )
    )

