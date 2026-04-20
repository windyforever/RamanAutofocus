from __future__ import annotations

from fastapi.testclient import TestClient

from raman_autofocus.app import create_app


def test_application_bootstrap_exposes_health_and_device_status() -> None:
    client = TestClient(create_app())

    health_response = client.get("/health")
    status_response = client.get("/devices/status")

    assert health_response.status_code == 200
    assert health_response.json()["status"] == "ok"
    assert status_response.status_code == 200
    assert "stage" in status_response.json()
    assert "raman" in status_response.json()
