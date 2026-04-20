from __future__ import annotations

import time

from fastapi.testclient import TestClient

from raman_autofocus.app import create_app


def _wait_for_terminal_status(client: TestClient, timeout_s: float = 3.0) -> dict[str, object]:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        response = client.get("/autofocus/status")
        payload = response.json()
        if payload["state"] in {"completed", "failed", "stopped"}:
            return payload
        time.sleep(0.05)
    raise AssertionError("Autofocus task did not reach terminal state in time.")


def test_device_endpoints_support_connect_move_and_acquire() -> None:
    with TestClient(create_app()) as client:
        disconnect_response = client.post("/devices/disconnect")
        connect_response = client.post("/devices/connect")
        position_response = client.get("/stage/position")
        move_response = client.post("/stage/move", json={"z": 1.25})
        acquire_response = client.post("/raman/acquire", json={"average_count": 2})

    assert disconnect_response.status_code == 200
    assert connect_response.status_code == 200
    assert position_response.status_code == 200
    assert move_response.status_code == 200
    assert move_response.json()["position"] == 1.25
    assert acquire_response.status_code == 200
    assert len(acquire_response.json()["axis"]) == len(acquire_response.json()["spectrum"])


def test_config_endpoints_return_and_update_runtime_config() -> None:
    with TestClient(create_app()) as client:
        get_response = client.get("/config")
        update_response = client.post(
            "/config",
            json={
                "devices": {
                    "raman": {
                        "integration_time_ms": 5,
                        "average_count": 2,
                    }
                }
            },
        )

    assert get_response.status_code == 200
    assert get_response.json()["devices"]["raman"]["integration_time_ms"] == 100
    assert update_response.status_code == 200
    assert update_response.json()["devices"]["raman"]["integration_time_ms"] == 5
    assert update_response.json()["devices"]["raman"]["average_count"] == 2


def test_autofocus_endpoints_run_and_expose_result_history() -> None:
    with TestClient(create_app()) as client:
        start_response = client.post(
            "/autofocus/start",
            json={
                "mode": "coarse_to_fine",
                "scan": {
                    "z_start": -1.0,
                    "z_end": 1.0,
                    "coarse_step_size": 0.5,
                    "fine_step_size": 0.1,
                    "settle_time_ms": 0,
                },
                "acquisition": {"integration_time_ms": 1, "average_count": 1},
                "metric": {"name": "total_intensity"},
            },
        )
        terminal_status = _wait_for_terminal_status(client)
        result_response = client.get("/autofocus/result")
        history_response = client.get("/autofocus/history")

    assert start_response.status_code == 202
    assert terminal_status["state"] == "completed"
    assert result_response.status_code == 200
    assert result_response.json()["status"] == "completed"
    assert history_response.status_code == 200
    assert len(history_response.json()["items"]) >= 1


def test_autofocus_stop_endpoint_requests_cooperative_stop() -> None:
    with TestClient(create_app()) as client:
        start_response = client.post(
            "/autofocus/start",
            json={
                "mode": "coarse_scan",
                "scan": {
                    "z_start": -1.0,
                    "z_end": 1.0,
                    "step_size": 0.05,
                    "settle_time_ms": 0,
                },
                "acquisition": {"integration_time_ms": 5, "average_count": 1},
                "metric": {"name": "total_intensity"},
            },
        )
        stop_response = client.post("/autofocus/stop")
        terminal_status = _wait_for_terminal_status(client)

    assert start_response.status_code == 202
    assert stop_response.status_code == 202
    assert terminal_status["state"] in {"stopped", "completed"}


def test_status_websocket_receives_autofocus_events() -> None:
    with TestClient(create_app()) as client:
        with client.websocket_connect("/ws/status") as websocket:
            response = client.post(
                "/autofocus/start",
                json={
                    "mode": "coarse_scan",
                    "scan": {
                        "z_start": -0.5,
                        "z_end": 0.5,
                        "step_size": 0.5,
                        "settle_time_ms": 0,
                    },
                    "acquisition": {"integration_time_ms": 1, "average_count": 1},
                    "metric": {"name": "total_intensity"},
                },
            )
            first_event = websocket.receive_json()
            second_event = websocket.receive_json()

    assert response.status_code == 202
    assert first_event["event"] in {"autofocus.started", "autofocus.progress"}
    assert second_event["event"] in {
        "autofocus.progress",
        "autofocus.completed",
        "autofocus.stopped",
    }
