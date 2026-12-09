from __future__ import annotations

import pytest
from app.models import AgentName, Mission, MissionStatus, TaskStatus
from app.store.local_store import LocalJsonStore
from app.tools import ToolRuntimeContext, get_tool_registry


@pytest.mark.asyncio
async def test_tool_registry_allowlist_and_validation(tmp_path):
    store = LocalJsonStore(data_dir=tmp_path)
    registry = get_tool_registry()
    ctx = ToolRuntimeContext(
        mission_id="mis_1",
        user_id="user_a",
        agent_name=AgentName.NEXUS,
        store=store,
    )

    # Disallowed tool
    res = await registry.execute("arbitrary_shell_exec", {"cmd": "ls"}, ctx)
    assert not res.success
    assert "not in the allowlisted" in (res.error or "")

    # Invalid schema
    res_bad = await registry.execute("calculate_dates", {"days_offset": 99999}, ctx)
    assert not res_bad.success
    assert "Invalid arguments" in (res_bad.error or "")

    # Valid utility tool
    res_ok = await registry.execute("calculate_dates", {"start_date": "2026-12-01", "days_offset": 7}, ctx)
    assert res_ok.success
    assert res_ok.data["target_date"] == "2026-12-08"


@pytest.mark.asyncio
async def test_task_and_document_tools_and_approval_gate(tmp_path):
    store = LocalJsonStore(data_dir=tmp_path)
    registry = get_tool_registry()
    mission = Mission(
        missionId="mis_2",
        userId="user_a",
        title="Hackathon",
        objective="Organize a college hackathon",
        status=MissionStatus.EXECUTION,
    )
    await store.save_mission(mission)

    ctx = ToolRuntimeContext(
        mission_id="mis_2",
        user_id="user_a",
        agent_name=AgentName.NEXUS,
        store=store,
        require_approval_for_sensitive=True,
    )

    # Create task
    t_res = await registry.execute(
        "create_task",
        {"title": "Draft Schedule", "description": "Create 7-day schedule"},
        ctx,
    )
    assert t_res.success
    task_id = t_res.data["task"]["taskId"]

    # Mark completed
    c_res = await registry.execute(
        "mark_task_completed",
        {"task_id": task_id, "result": "Schedule drafted"},
        ctx,
    )
    assert c_res.success
    assert c_res.data["task"]["status"] == TaskStatus.COMPLETED.value

    # Progress calculation
    p_res = await registry.execute("calculate_mission_progress", {}, ctx)
    assert p_res.success
    assert p_res.data["progress"] == 100

    # Sensitive tool requires approval
    a_res = await registry.execute(
        "generate_registration_announcement",
        {"title": "Hackathon Registration", "content": "Join our college hackathon!"},
        ctx,
    )
    assert not a_res.success
    assert a_res.requiresApproval is True

    # Bypass approval after human approves
    a_ok = await registry.execute(
        "generate_registration_announcement",
        {"title": "Hackathon Registration", "content": "Join our college hackathon!"},
        ctx,
        bypass_approval=True,
    )
    assert a_ok.success
    deliverables = await store.list_deliverables("mis_2", user_id="user_a")
    assert len(deliverables) == 1

