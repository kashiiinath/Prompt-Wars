from __future__ import annotations

import uuid
from typing import Any
from pydantic import BaseModel, Field

from app.models import AgentName, MissionTask, Priority, TaskStatus, utc_now
from app.tools.registry import RegisteredTool, ToolRegistry, ToolRuntimeContext


class CreateTaskInput(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=2, max_length=2000)
    assigned_agent: AgentName = AgentName.NEXUS
    priority: Priority = Priority.MEDIUM
    dependencies: list[str] = Field(default_factory=list)
    estimated_effort: str = "1h"


class UpdateTaskInput(BaseModel):
    task_id: str
    title: str | None = None
    description: str | None = None
    status: TaskStatus | None = None
    result: str | None = None


class MarkTaskCompletedInput(BaseModel):
    task_id: str
    result: str = Field(..., min_length=1)


class ChangePriorityInput(BaseModel):
    task_id: str
    priority: Priority


class AssignTaskInput(BaseModel):
    task_id: str
    assigned_agent: AgentName


class ViewTaskDependenciesInput(BaseModel):
    task_id: str | None = None


async def _create_task(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    task = MissionTask(
        taskId=f"task_{uuid.uuid4().hex[:10]}",
        missionId=ctx.mission_id,
        userId=ctx.user_id,
        title=args["title"],
        description=args["description"],
        assignedAgent=AgentName(args["assigned_agent"]),
        priority=Priority(args["priority"]),
        dependencies=args.get("dependencies", []),
        estimatedEffort=args.get("estimated_effort", "1h"),
    )
    await ctx.store.save_task(task)
    if ctx.emit_event:
        await ctx.emit_event({"type": "task_updated", "payload": task.model_dump()})
    return {"task": task.model_dump()}


async def _update_task(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    task = await ctx.store.get_task(args["task_id"])
    if not task or task.missionId != ctx.mission_id:
        raise ValueError(f"Task {args['task_id']} not found in mission {ctx.mission_id}")
    if args.get("title") is not None:
        task.title = args["title"]
    if args.get("description") is not None:
        task.description = args["description"]
    if args.get("status") is not None:
        task.status = TaskStatus(args["status"])
    if args.get("result") is not None:
        task.result = args["result"]
    task.updatedAt = utc_now()
    await ctx.store.save_task(task)
    if ctx.emit_event:
        await ctx.emit_event({"type": "task_updated", "payload": task.model_dump()})
    return {"task": task.model_dump()}


async def _mark_task_completed(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    task = await ctx.store.get_task(args["task_id"])
    if not task or task.missionId != ctx.mission_id:
        raise ValueError(f"Task {args['task_id']} not found in mission {ctx.mission_id}")
    task.status = TaskStatus.COMPLETED
    task.result = args["result"]
    task.updatedAt = utc_now()
    await ctx.store.save_task(task)
    if ctx.emit_event:
        await ctx.emit_event({"type": "task_updated", "payload": task.model_dump()})
    return {"task": task.model_dump()}


async def _change_priority(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    task = await ctx.store.get_task(args["task_id"])
    if not task or task.missionId != ctx.mission_id:
        raise ValueError(f"Task {args['task_id']} not found")
    task.priority = Priority(args["priority"])
    task.updatedAt = utc_now()
    await ctx.store.save_task(task)
    return {"task": task.model_dump()}


async def _assign_task(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    task = await ctx.store.get_task(args["task_id"])
    if not task or task.missionId != ctx.mission_id:
        raise ValueError(f"Task {args['task_id']} not found")
    task.assignedAgent = AgentName(args["assigned_agent"])
    task.updatedAt = utc_now()
    await ctx.store.save_task(task)
    return {"task": task.model_dump()}


async def _view_task_dependencies(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    tasks = await ctx.store.list_tasks(ctx.mission_id, user_id=ctx.user_id)
    target_id = args.get("task_id")
    if target_id:
        tasks = [t for t in tasks if t.taskId == target_id]
    return {
        "dependencies": [
            {
                "taskId": t.taskId,
                "title": t.title,
                "status": t.status.value,
                "dependsOn": t.dependencies,
            }
            for t in tasks
        ]
    }


def register_task_tools(registry: ToolRegistry) -> None:
    registry.register(
        RegisteredTool(
            name="create_task",
            description="Create a new mission task with assigned agent, priority, and dependencies.",
            category="task",
            input_schema=CreateTaskInput,
            handler=_create_task,
        )
    )
    registry.register(
        RegisteredTool(
            name="update_task",
            description="Update an existing mission task's fields or status.",
            category="task",
            input_schema=UpdateTaskInput,
            handler=_update_task,
        )
    )
    registry.register(
        RegisteredTool(
            name="mark_task_completed",
            description="Mark a mission task as COMPLETED with its verified result.",
            category="task",
            input_schema=MarkTaskCompletedInput,
            handler=_mark_task_completed,
        )
    )
    registry.register(
        RegisteredTool(
            name="change_priority",
            description="Change the priority of an existing mission task.",
            category="task",
            input_schema=ChangePriorityInput,
            handler=_change_priority,
        )
    )
    registry.register(
        RegisteredTool(
            name="assign_task",
            description="Reassign a mission task to a specific specialized agent.",
            category="task",
            input_schema=AssignTaskInput,
            handler=_assign_task,
        )
    )
    registry.register(
        RegisteredTool(
            name="view_task_dependencies",
            description="Inspect task dependencies and their current completion status.",
            category="task",
            input_schema=ViewTaskDependenciesInput,
            handler=_view_task_dependencies,
        )
    )

