from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse, Response
from sse_starlette.sse import EventSourceResponse

from app.agents.engine import MissionExecutionEngine
from app.auth import AuthenticatedUser, get_current_user
from app.config import settings
from app.models import (
    ApprovalDecisionRequest,
    Mission,
    MissionCreateRequest,
    MissionStatus,
    TaskStatus,
    utc_now,
)
from app.store import get_store
from app.store.base import PersistenceStore
from app.tools import get_tool_registry
from app.tools.pdf_export import build_deliverable_pdf, build_mission_pdf

router = APIRouter(prefix="/api/v1")

# Singleton engine instance
_engine: MissionExecutionEngine | None = None

# Simple in-memory sliding-window rate limiter per user
_rate_buckets: dict[str, list[float]] = defaultdict(list)


def get_engine() -> MissionExecutionEngine:
    global _engine
    if _engine is None:
        _engine = MissionExecutionEngine(store=get_store(), registry=get_tool_registry())
    return _engine


async def check_rate_limit(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    now = time.time()
    window = 60.0
    bucket = [ts for ts in _rate_buckets[user.uid] if now - ts < window]
    if len(bucket) >= settings.rate_limit_requests_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait a moment before sending more requests.",
        )
    bucket.append(now)
    _rate_buckets[user.uid] = bucket
    return user


@router.get("/system/status")
async def system_status(store: PersistenceStore = Depends(get_store)) -> dict[str, Any]:
    return {
        "status": "ok",
        "gemini_configured": settings.is_gemini_configured,
        "gemini_model": settings.gemini_model,
        "firebase_configured": settings.is_firebase_configured,
        "storage_backend": store.backend_name,
        "dev_auth_enabled": settings.allow_dev_auth,
        "tools_registered": len(get_tool_registry().list_tools()),
    }


@router.get("/tools")
async def list_tools(user: AuthenticatedUser = Depends(check_rate_limit)) -> dict[str, Any]:
    return {"tools": get_tool_registry().list_tools()}


@router.post("/missions", response_model=Mission, status_code=status.HTTP_201_CREATED)
async def create_mission(
    payload: MissionCreateRequest,
    user: AuthenticatedUser = Depends(check_rate_limit),
    store: PersistenceStore = Depends(get_store),
    engine: MissionExecutionEngine = Depends(get_engine),
) -> Mission:
    await store.upsert_user(
        user.uid,
        {"userId": user.uid, "email": user.email, "name": user.name, "lastSeenAt": utc_now()},
    )
    title = payload.title.strip() if payload.title else f"Mission: {payload.objective[:60].strip()}"
    mission = Mission(
        missionId=f"mis_{uuid.uuid4().hex[:10]}",
        userId=user.uid,
        title=title,
        objective=payload.objective.strip(),
        status=MissionStatus.MISSION_CREATED,
        progress=0,
        priority=payload.priority,
        deadline=payload.deadline,
        constraints=payload.constraints,
        requireApprovalForSensitive=payload.require_approval_for_sensitive,
    )
    await store.save_mission(mission)
    engine.start_mission_background(mission)
    return mission


@router.get("/missions")
async def list_missions(
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
) -> dict[str, Any]:
    missions = await store.list_missions(user.uid)
    return {"missions": [m.model_dump() for m in missions]}


@router.get("/missions/{mission_id}")
async def get_mission_detail(
    mission_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
) -> dict[str, Any]:
    mission = await store.get_mission(mission_id, user_id=user.uid)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    tasks = await store.list_tasks(mission_id, user_id=user.uid)
    agent_runs = await store.list_agent_runs(mission_id=mission_id, user_id=user.uid)
    activities = await store.list_activities(mission_id=mission_id, user_id=user.uid, limit=250)
    approvals = await store.list_approvals(mission_id=mission_id, user_id=user.uid)
    deliverables = await store.list_deliverables(mission_id=mission_id, user_id=user.uid)
    return {
        "mission": mission.model_dump(),
        "tasks": [t.model_dump() for t in tasks],
        "agentRuns": [r.model_dump() for r in agent_runs],
        "activities": [a.model_dump() for a in activities],
        "approvals": [a.model_dump() for a in approvals],
        "deliverables": [d.model_dump() for d in deliverables],
    }


@router.delete("/missions/{mission_id}")
async def delete_mission(
    mission_id: str,
    user: AuthenticatedUser = Depends(check_rate_limit),
    store: PersistenceStore = Depends(get_store),
) -> dict[str, Any]:
    deleted = await store.delete_mission(mission_id, user_id=user.uid)
    if not deleted:
        raise HTTPException(status_code=404, detail="Mission not found")
    return {"deleted": True, "missionId": mission_id}


@router.post("/missions/{mission_id}/pause", response_model=Mission)
async def pause_mission(
    mission_id: str,
    user: AuthenticatedUser = Depends(check_rate_limit),
    engine: MissionExecutionEngine = Depends(get_engine),
) -> Mission:
    try:
        return await engine.pause_mission(mission_id, user.uid)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/missions/{mission_id}/resume", response_model=Mission)
async def resume_mission(
    mission_id: str,
    user: AuthenticatedUser = Depends(check_rate_limit),
    engine: MissionExecutionEngine = Depends(get_engine),
) -> Mission:
    try:
        return await engine.resume_mission(mission_id, user.uid)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/missions/{mission_id}/cancel", response_model=Mission)
async def cancel_mission(
    mission_id: str,
    user: AuthenticatedUser = Depends(check_rate_limit),
    engine: MissionExecutionEngine = Depends(get_engine),
) -> Mission:
    try:
        return await engine.cancel_mission(mission_id, user.uid)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/missions/{mission_id}/tasks/{task_id}/retry")
async def retry_task(
    mission_id: str,
    task_id: str,
    user: AuthenticatedUser = Depends(check_rate_limit),
    store: PersistenceStore = Depends(get_store),
    engine: MissionExecutionEngine = Depends(get_engine),
) -> dict[str, Any]:
    mission = await store.get_mission(mission_id, user_id=user.uid)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    task = await store.get_task(task_id)
    if not task or task.missionId != mission_id or task.userId != user.uid:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = TaskStatus.PENDING
    task.error = None
    task.retryCount += 1
    task.updatedAt = utc_now()
    await store.save_task(task)
    engine.start_mission_background(mission)
    return {"task": task.model_dump()}


@router.get("/missions/{mission_id}/stream")
async def stream_mission(
    mission_id: str,
    request: Request,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
    engine: MissionExecutionEngine = Depends(get_engine),
):
    mission = await store.get_mission(mission_id, user_id=user.uid)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    queue = engine.subscribe(mission_id)

    async def event_generator():
        try:
            yield {
                "event": "connected",
                "data": json.dumps({"missionId": mission_id, "status": mission.status.value}),
            }
            while True:
                if await request.is_disconnected():
                    break
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield {
                        "event": item.get("type", "update"),
                        "data": json.dumps(item.get("payload", {})),
                    }
                except asyncio.TimeoutError:
                    yield {"event": "heartbeat", "data": json.dumps({"ts": utc_now()})}
        finally:
            engine.unsubscribe(mission_id, queue)

    return EventSourceResponse(event_generator())


@router.post("/approvals/{approval_id}/decide")
async def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    user: AuthenticatedUser = Depends(check_rate_limit),
    engine: MissionExecutionEngine = Depends(get_engine),
) -> dict[str, Any]:
    try:
        resolved = await engine.resolve_approval(approval_id, user.uid, payload)
        return {"approval": resolved.model_dump()}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/agents/runs")
async def list_agent_runs(
    mission_id: str | None = None,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
) -> dict[str, Any]:
    runs = await store.list_agent_runs(mission_id=mission_id, user_id=user.uid)
    return {"agentRuns": [r.model_dump() for r in runs]}


@router.get("/activities")
async def list_activities(
    mission_id: str | None = None,
    limit: int = 150,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
) -> dict[str, Any]:
    logs = await store.list_activities(mission_id=mission_id, user_id=user.uid, limit=min(limit, 500))
    return {"activities": [a.model_dump() for a in logs]}


@router.get("/deliverables")
async def list_deliverables(
    mission_id: str | None = None,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
) -> dict[str, Any]:
    items = await store.list_deliverables(mission_id=mission_id, user_id=user.uid)
    return {"deliverables": [d.model_dump() for d in items]}


@router.get("/missions/{mission_id}/export-pdf")
async def export_mission_pdf(
    mission_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
):
    mission = await store.get_mission(mission_id, user_id=user.uid)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    tasks = await store.list_tasks(mission_id, user_id=user.uid)
    deliverables = await store.list_deliverables(mission_id=mission_id, user_id=user.uid)
    pdf_bytes, filename = build_mission_pdf(mission, tasks, deliverables)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/deliverables/{deliverable_id}/download")
async def download_deliverable(
    deliverable_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
):
    item = await store.get_deliverable(deliverable_id, user_id=user.uid)
    if not item:
        raise HTTPException(status_code=404, detail="Deliverable not found")
    return PlainTextResponse(
        content=item.content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{item.filename}"'},
    )


@router.get("/deliverables/{deliverable_id}/download-pdf")
async def download_deliverable_pdf(
    deliverable_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    store: PersistenceStore = Depends(get_store),
):
    item = await store.get_deliverable(deliverable_id, user_id=user.uid)
    if not item:
        raise HTTPException(status_code=404, detail="Deliverable not found")
    pdf_bytes, filename = build_deliverable_pdf(item)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

