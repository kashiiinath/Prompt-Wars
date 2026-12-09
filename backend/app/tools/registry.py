from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, ValidationError

from app.models import ActivityLog, AgentName
from app.store.base import PersistenceStore

logger = logging.getLogger("mission_x.tools")


class ToolExecutionResult(BaseModel):
    success: bool
    toolName: str
    data: dict[str, Any] = {}
    error: str | None = None
    requiresApproval: bool = False
    approvalReason: str | None = None


@dataclass
class RegisteredTool:
    name: str
    description: str
    category: str
    input_schema: type[BaseModel]
    handler: Callable[[dict[str, Any], ToolRuntimeContext], Awaitable[dict[str, Any]]]
    requires_approval: bool = False
    approval_reason: str | None = None


@dataclass
class ToolRuntimeContext:
    mission_id: str
    user_id: str
    agent_name: AgentName
    store: PersistenceStore
    require_approval_for_sensitive: bool = True
    emit_event: Callable[[dict[str, Any]], Awaitable[None]] | None = None


class ToolRegistry:
    """Allowlisted, schema-validated, logged tool registry."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.name] = tool

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "category": t.category,
                "requires_approval": t.requires_approval,
                "schema": t.input_schema.model_json_schema(),
            }
            for t in self._tools.values()
        ]

    def is_allowed(self, tool_name: str) -> bool:
        return tool_name in self._tools

    def get_tool(self, tool_name: str) -> RegisteredTool | None:
        return self._tools.get(tool_name)

    async def execute(
        self,
        tool_name: str,
        raw_args: dict[str, Any],
        ctx: ToolRuntimeContext,
        bypass_approval: bool = False,
    ) -> ToolExecutionResult:
        tool = self._tools.get(tool_name)
        if not tool:
            err = f"Tool '{tool_name}' is not in the allowlisted tool registry."
            await self._log(ctx, "AGENT_ERROR", err, {"tool": tool_name})
            return ToolExecutionResult(success=False, toolName=tool_name, error=err)

        try:
            validated = tool.input_schema(**raw_args)
        except ValidationError as exc:
            err = f"Invalid arguments for tool '{tool_name}': {exc}"
            await self._log(ctx, "AGENT_ERROR", err, {"tool": tool_name})
            return ToolExecutionResult(success=False, toolName=tool_name, error=err)

        await self._log(
            ctx,
            "TOOL_CALL",
            f"{ctx.agent_name.value} invoking tool `{tool_name}`",
            {"tool": tool_name, "args": validated.model_dump()},
        )

        if tool.requires_approval and ctx.require_approval_for_sensitive and not bypass_approval:
            return ToolExecutionResult(
                success=False,
                toolName=tool_name,
                data=validated.model_dump(),
                requiresApproval=True,
                approvalReason=tool.approval_reason or f"Tool '{tool_name}' performs a sensitive external/publishing action.",
            )

        try:
            output = await tool.handler(validated.model_dump(), ctx)
            await self._log(
                ctx,
                "TOOL_RESULT",
                f"Tool `{tool_name}` completed successfully",
                {"tool": tool_name, "output_keys": list(output.keys())},
            )
            return ToolExecutionResult(success=True, toolName=tool_name, data=output)
        except Exception as exc:
            logger.exception("Tool %s failed", tool_name)
            err = f"Tool '{tool_name}' execution error: {exc}"
            await self._log(ctx, "AGENT_ERROR", err, {"tool": tool_name})
            return ToolExecutionResult(success=False, toolName=tool_name, error=err)

    async def _log(
        self,
        ctx: ToolRuntimeContext,
        event_type: str,
        message: str,
        metadata: dict[str, Any],
    ) -> None:
        log = ActivityLog(
            logId=f"log_{uuid.uuid4().hex[:12]}",
            missionId=ctx.mission_id,
            userId=ctx.user_id,
            agentName=ctx.agent_name.value,
            eventType=event_type,  # type: ignore[arg-type]
            message=message,
            metadata=metadata,
        )
        await ctx.store.append_activity(log)
        if ctx.emit_event:
            await ctx.emit_event({"type": "activity", "payload": log.model_dump()})

