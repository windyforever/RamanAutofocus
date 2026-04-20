from __future__ import annotations

from fastapi.testclient import TestClient

from raman_autofocus.app import create_app


def test_stage_move_returns_400_when_target_is_out_of_bounds() -> None:
    with TestClient(create_app()) as client:
        response = client.post("/stage/move", json={"z": 999.0})

    assert response.status_code == 400
    assert "outside limits" in response.json()["detail"]


def test_raman_acquire_returns_503_when_devices_are_disconnected() -> None:
    with TestClient(create_app()) as client:
        client.post("/devices/disconnect")
        response = client.post("/raman/acquire", json={"average_count": 1})

    assert response.status_code == 503
    assert "not connected" in response.json()["detail"].lower()


def test_duplicate_autofocus_start_returns_running_state_without_new_task() -> None:
    payload = {
        "mode": "coarse_scan",
        "scan": {
            "z_start": -1.0,
            "z_end": 1.0,
            "step_size": 0.05,
            "settle_time_ms": 0,
        },
        "acquisition": {"integration_time_ms": 5, "average_count": 1},
        "metric": {"name": "total_intensity"},
    }

    with TestClient(create_app()) as client:
        first_response = client.post("/autofocus/start", json=payload)
        second_response = client.post("/autofocus/start", json=payload)

    assert first_response.status_code == 202
    assert second_response.status_code == 202
    assert second_response.json()["state"] == "running"
    assert second_response.json()["task_id"] == first_response.json()["task_id"]


def test_autofocus_result_returns_404_when_no_run_has_completed() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/autofocus/result")

    assert response.status_code == 404
    assert "no autofocus result" in response.json()["detail"].lower()
