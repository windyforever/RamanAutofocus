# Raman Autofocus

Engineering-oriented Python backend for Raman-signal-based autofocus.

Current progress:

- Stage 1: project scaffold, device abstractions, mock hardware, config models
- Stage 2: autofocus core, preprocessing, focus metrics, scan persistence
- Stage 3: FastAPI REST API, WebSocket status push, background autofocus tasks, Python SDK

## Quick Start

```bash
python -m pip install -e .[dev]
uvicorn raman_autofocus.main:app --reload
```

Server defaults to `http://127.0.0.1:8000`.

## Main Endpoints

- `GET /health`
- `POST /devices/connect`
- `POST /devices/disconnect`
- `GET /devices/status`
- `GET /stage/position`
- `POST /stage/move`
- `POST /raman/acquire`
- `POST /autofocus/start`
- `POST /autofocus/stop`
- `GET /autofocus/status`
- `GET /autofocus/result`
- `GET /autofocus/history`
- `GET /config`
- `POST /config`
- `WS /ws/status`

## Mock Examples

Device bootstrap:

```bash
python -m raman_autofocus.examples.mock_bootstrap
```

Autofocus run:

```bash
python -m raman_autofocus.examples.mock_autofocus_run
```

## SDK Example

```python
from raman_autofocus.sdk.client import RamanAutofocusClient

client = RamanAutofocusClient(base_url="http://127.0.0.1:8000")
task = client.start_autofocus(
    {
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
    }
)

status = client.get_autofocus_status()
if status["state"] == "completed":
    result = client.get_autofocus_result()
    print(result["best_z"])
```

## Test

```bash
pytest -q
```
