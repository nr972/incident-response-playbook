from unittest.mock import patch

from fastapi.testclient import TestClient


def test_health_check(client: TestClient):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "incident-response-playbook"


def test_shutdown_endpoint(client: TestClient):
    """Verify shutdown returns 200 with correct payload.
    Mock the actual termination to avoid killing the test process.
    """
    with patch("irp_app.api.health.threading.Timer") as mock_timer:
        response = client.post("/api/shutdown")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "shutting_down"
        # Verify a timer was scheduled
        mock_timer.assert_called_once()
        assert mock_timer.call_args[0][0] == 0.5
