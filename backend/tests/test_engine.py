from __future__ import annotations

import asyncio
import json
import pytest

from app.agents import engine as engine_mod
from app.agents.engine import MissionExecutionEngine
from app.config import settings
from app.models import ApprovalDecisionRequest, ApprovalStatus, Mission, MissionStatus, TaskStatus
from app.store.local_store import LocalJsonStore
from app.tools import get_tool_registry


@pytest.mark.asyncio
async def test_autonomous_engine_lifecycle_with_approval(tmp_path, monkeypatch):
    store = LocalJsonStore(data_dir=tmp_path)
    registry = get_tool_registry()
    exec_engine = MissionExecutionEngine(store=store, registry=registry)

    monkeypatch.setattr(settings, "google_api_key", "test-key-for-mock")

    async def fake_run_adk_agent(agent, session_service, user_id, session_id, prompt, timeout_seconds=90):
        if agent.name == "ORACLE":
            return "Research brief: 100 students need 24h venue, Wi-Fi, mentors, prizes.", []
        if agent.name == "STRATEGIST":
            plan = {
                "missionTitle": "College Hackathon 100",
                "strategySummary": "7-day execution plan",
                "subtasks": [
                    {
                        "key": "T1",
                        "title": "Create 7-Day Event Schedule",
                        "description": "Generate detailed schedule",
                        "assignedAgent": "NEXUS",
                        "priority": "HIGH",
                        "dependencies": [],
                        "estimatedEffort": "1h",
                        "toolToUse": "generate_event_schedule",
                        "requiresApproval": False,
                    },
                    {
                        "key": "T2",
                        "title": "Publish Registration Announcement",
                        "description": "Draft registration announcement",
                        "assignedAgent": "NEXUS",
                        "priority": "CRITICAL",
                        "dependencies": ["T1"],
                        "estimatedEffort": "30m",
                        "toolToUse": "generate_registration_announcement",
                        "requiresApproval": True,
                    },
                ],
            }
            return json.dumps(plan), []
        if agent.name == "NEXUS":
            if "Create 7-Day Event Schedule" in prompt:
                return "# 7-Day Schedule\nDay 1: Kickoff\nDay 7: Demo Day", []
            return "Drafted registration announcement", [
                {
                    "type": "function_response",
                    "name": "generate_registration_announcement",
                    "response": {
                        "requiresApproval": True,
                        "approvalReason": "Human approval needed",
                        "data": {"title": "Hackathon Open!", "content": "Register now for 100-student hackathon!"},
                    },
                }
            ]
        if agent.name == "SENTINEL":
            return json.dumps(
                {
                    "approved": True,
                    "completenessScore": 95,
                    "findings": ["All deliverables verified"],
                    "missingItems": [],
                    "recommendedAction": "COMPLETE",
                    "summary": "Verified.",
                }
            ), []
        return "# Final Report\nMission accomplished.", []

    monkeypatch.setattr(engine_mod, "run_adk_agent", fake_run_adk_agent)

    mission = Mission(
        missionId="mis_test_1",
        userId="user_1",
        title="Test Hackathon",
        objective="Organize a college hackathon for 100 students within 7 days.",
        requireApprovalForSensitive=True,
    )
    await store.save_mission(mission)

    run_task = asyncio.create_task(exec_engine.run_mission("mis_test_1", "user_1"))

    # Wait until approval is requested
    approval_id = None
    for _ in range(50):
        approvals = await store.list_approvals("mis_test_1", user_id="user_1")
        if approvals:
            approval_id = approvals[0].approvalId
            break
        await asyncio.sleep(0.05)

    assert approval_id is not None
    paused_mission = await store.get_mission("mis_test_1", user_id="user_1")
    assert paused_mission is not None
    assert paused_mission.status == MissionStatus.WAITING_FOR_APPROVAL

    # Approve it
    resolved = await exec_engine.resolve_approval(
        approval_id,
        "user_1",
        ApprovalDecisionRequest(decision="APPROVE", note="Looks good!"),
    )
    assert resolved.status == ApprovalStatus.APPROVED

    await asyncio.wait_for(run_task, timeout=10)

    final_mission = await store.get_mission("mis_test_1", user_id="user_1")
    assert final_mission is not None
    assert final_mission.status == MissionStatus.COMPLETED
    assert final_mission.progress == 100
    assert final_mission.finalReport is not None

    tasks = await store.list_tasks("mis_test_1", user_id="user_1")
    assert len(tasks) == 2
    assert all(t.status == TaskStatus.COMPLETED for t in tasks)

    deliverables = await store.list_deliverables("mis_test_1", user_id="user_1")
    assert len(deliverables) >= 2

