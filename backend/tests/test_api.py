from __future__ import annotations

from fastapi.testclient import TestClient
from app.main import app


def test_health_and_system_status():
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    status_res = client.get("/api/v1/system/status")
    assert status_res.status_code == 200
    body = status_res.json()
    assert "gemini_configured" in body
    assert "google_api_key" not in body  # Never expose API keys


def test_user_isolation_between_users():
    client = TestClient(app)

    # User A creates a mission (with dev auth header)
    create_res = client.post(
        "/api/v1/missions",
        json={"objective": "Plan a developer conference for 50 people"},
        headers={"X-Dev-User-Id": "user_alpha"},
    )
    assert create_res.status_code == 201
    mission_id = create_res.json()["missionId"]

    # User B cannot access User A's mission
    get_res = client.get(
        f"/api/v1/missions/{mission_id}",
        headers={"X-Dev-User-Id": "user_beta"},
    )
    assert get_res.status_code == 404

    # User A can access it
    get_a = client.get(
        f"/api/v1/missions/{mission_id}",
        headers={"X-Dev-User-Id": "user_alpha"},
    )
    assert get_a.status_code == 200

    # User A can export PDF
    pdf_res = client.get(
        f"/api/v1/missions/{mission_id}/export-pdf",
        headers={"X-Dev-User-Id": "user_alpha"},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # Clean up
    client.delete(
        f"/api/v1/missions/{mission_id}",
        headers={"X-Dev-User-Id": "user_alpha"},
    )

