from __future__ import annotations

import httpx

from raman_autofocus.sdk.client import RamanAutofocusClient


def test_sdk_wraps_stage3_endpoints_with_mock_transport() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path == "/devices/status":
            return httpx.Response(
                200,
                json={
                    "stage": {"connected": True, "mode": "mock"},
                    "raman": {"connected": True, "mode": "mock"},
                },
            )
        if request.url.path == "/autofocus/start":
            return httpx.Response(202, json={"task_id": "task-1", "state": "running"})
        if request.url.path == "/autofocus/stop":
            return httpx.Response(202, json={"task_id": "task-1", "state": "running"})
        if request.url.path == "/autofocus/status":
            return httpx.Response(200, json={"task_id": "task-1", "state": "completed"})
        if request.url.path == "/autofocus/result":
            return httpx.Response(200, json={"run_id": "run-1", "status": "completed"})
        if request.url.path == "/autofocus/history":
            return httpx.Response(200, json={"items": [{"run_id": "run-1", "status": "completed"}]})
        if request.url.path == "/config":
            return httpx.Response(200, json={"app": {"name": "Raman Autofocus", "host": "127.0.0.1", "port": 8000}, "devices": {"stage": {"mock": True, "settle_time_ms": 100, "limits": {"lower": -10.0, "upper": 10.0}}, "raman": {"mock": True, "integration_time_ms": 100, "average_count": 1}}, "autofocus": {"mode": "coarse_scan", "scan": {"z_start": -3.0, "z_end": 3.0, "step_size": 0.2, "coarse_step_size": 0.5, "fine_step_size": 0.1, "settle_time_ms": 100}, "metric": {"name": "total_intensity", "parameters": {}}, "preprocessing": {"enabled": False, "crop_min": None, "crop_max": None, "savgol_window_length": None, "savgol_polyorder": None, "baseline_correction": False, "normalize": False}}})
        raise AssertionError(f"Unexpected request: {request.method} {request.url}")

    client = RamanAutofocusClient(
        base_url="http://testserver",
        transport=httpx.MockTransport(handler),
    )

    assert client.get_health()["status"] == "ok"
    assert client.get_device_status()["stage"]["connected"] is True
    assert client.start_autofocus({"mode": "coarse_scan"})["state"] == "running"
    assert client.stop_autofocus()["task_id"] == "task-1"
    assert client.get_autofocus_status()["state"] == "completed"
    assert client.get_autofocus_result()["status"] == "completed"
    assert client.get_autofocus_history()["items"][0]["run_id"] == "run-1"
    assert client.get_config()["app"]["name"] == "Raman Autofocus"
