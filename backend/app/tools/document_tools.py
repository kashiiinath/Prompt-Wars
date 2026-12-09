from __future__ import annotations

import re
import uuid
from typing import Any
from pydantic import BaseModel, Field

from app.models import Deliverable
from app.tools.registry import RegisteredTool, ToolRegistry, ToolRuntimeContext


class DocumentInput(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=10)
    filename: str | None = None


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug[:60] or "document"


async def _save_deliverable(
    args: dict[str, Any],
    ctx: ToolRuntimeContext,
    doc_type: str,
    default_suffix: str,
) -> dict[str, Any]:
    title = args["title"].strip()
    filename = args.get("filename") or f"{_slugify(title)}-{default_suffix}.md"
    if not filename.endswith((".md", ".txt", ".json", ".csv")):
        filename = f"{filename}.md"

    deliverable = Deliverable(
        deliverableId=f"deliv_{uuid.uuid4().hex[:10]}",
        missionId=ctx.mission_id,
        userId=ctx.user_id,
        title=title,
        docType=doc_type,
        filename=filename,
        content=args["content"],
        createdBy=ctx.agent_name,
    )
    await ctx.store.save_deliverable(deliverable)
    if ctx.emit_event:
        await ctx.emit_event({"type": "deliverable_created", "payload": deliverable.model_dump()})
    return {
        "deliverableId": deliverable.deliverableId,
        "title": deliverable.title,
        "filename": deliverable.filename,
        "docType": deliverable.docType,
        "bytes": len(deliverable.content.encode("utf-8")),
    }


async def _generate_markdown_document(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    return await _save_deliverable(args, ctx, "markdown_document", "doc")


async def _generate_event_schedule(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    return await _save_deliverable(args, ctx, "event_schedule", "schedule")


async def _generate_checklist(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    return await _save_deliverable(args, ctx, "checklist", "checklist")


async def _generate_mission_report(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    return await _save_deliverable(args, ctx, "mission_report", "report")


async def _generate_registration_announcement(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    return await _save_deliverable(args, ctx, "announcement", "announcement")


def register_document_tools(registry: ToolRegistry) -> None:
    registry.register(
        RegisteredTool(
            name="generate_markdown_document",
            description="Save a structured Markdown document deliverable for the user.",
            category="document",
            input_schema=DocumentInput,
            handler=_generate_markdown_document,
        )
    )
    registry.register(
        RegisteredTool(
            name="generate_event_schedule",
            description="Save a structured event schedule or timeline deliverable.",
            category="document",
            input_schema=DocumentInput,
            handler=_generate_event_schedule,
        )
    )
    registry.register(
        RegisteredTool(
            name="generate_checklist",
            description="Save an actionable preparation or operational checklist deliverable.",
            category="document",
            input_schema=DocumentInput,
            handler=_generate_checklist,
        )
    )
    registry.register(
        RegisteredTool(
            name="generate_mission_report",
            description="Save the final executive mission report deliverable.",
            category="document",
            input_schema=DocumentInput,
            handler=_generate_mission_report,
        )
    )
    registry.register(
        RegisteredTool(
            name="generate_registration_announcement",
            description="Prepare a public registration announcement draft. Requires human approval before finalizing.",
            category="document",
            input_schema=DocumentInput,
            handler=_generate_registration_announcement,
            requires_approval=True,
            approval_reason="Publishing or finalizing an external registration announcement requires human review and approval.",
        )
    )

