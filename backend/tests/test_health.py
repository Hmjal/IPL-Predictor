"""Smoke tests for Phase 2/6 health endpoint."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_200() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert "X-Request-ID" in response.headers
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "IPL AI Win Predictor API"
        assert "timestamp" in data
