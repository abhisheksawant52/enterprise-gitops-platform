"""Health/readiness and API smoke tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from gitops_platform.config import Settings
from gitops_platform.main import create_app


def _client() -> TestClient:
    return TestClient(create_app(Settings(log_json=False)))


def test_health_ok() -> None:
    resp = _client().get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "gitops-platform"


def test_ready_ok() -> None:
    resp = _client().get("/ready")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"


def test_reconcile_returns_report() -> None:
    resp = _client().post("/api/v1/reconcile")
    assert resp.status_code == 200
    body = resp.json()
    assert "total" in body
    assert "drifted" in body


def test_onboard_tenant() -> None:
    client = _client()
    resp = client.post(
        "/api/v1/tenants",
        json={"name": "Payments Team", "team_email": "payments@example.com"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["slug"] == "payments-team"
    assert body["project"] == "tenant-payments-team"
