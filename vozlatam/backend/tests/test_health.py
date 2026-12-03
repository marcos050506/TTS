import pytest
from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient):
    """Test GET /api/v1/health retorna estado ok con motor mock."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"
    assert data["engine"] == "mock"
    assert data["engine_ready"] is True
    assert "version" in data


def test_health_engine_ready_mock(client: TestClient):
    """Verifica que mock engine siempre está listo."""
    response = client.get("/api/v1/health")
    assert response.json()["engine_ready"] is True