# API Reference

Base URL: `http://127.0.0.1:8000`

## REST API

### `GET /health`

Returns service health.

Response:

```json
{"status": "ok"}
```

### `POST /devices/connect`

Connects the stage and Raman device.

### `POST /devices/disconnect`

Disconnects the stage and Raman device.

### `GET /devices/status`

Returns current device state snapshots.

### `GET /stage/position`

Returns current Z position.

Response:

```json
{"position": 0.0}
```

### `POST /stage/move`

Moves to an absolute Z position.

Request:

```json
{"z": 1.25}
```

Error semantics:

- `400`: requested Z is outside software limits
- `503`: stage is disconnected or unavailable

### `POST /raman/acquire`

Acquires one averaged Raman spectrum at the current Z.

Request:

```json
{
  "integration_time_ms": 10,
  "average_count": 2
}
```

Response fields:

- `axis`: spectral axis list
- `spectrum`: intensity list
- `z_position`: acquisition Z position

Error semantics:

- `503`: Raman device is disconnected or unavailable

### `POST /autofocus/start`

Starts a background autofocus task.

Minimal request:

```json
{
  "mode": "coarse_scan",
  "scan": {
    "z_start": -1.0,
    "z_end": 1.0,
    "step_size": 0.1,
    "settle_time_ms": 0
  },
  "acquisition": {
    "integration_time_ms": 1,
    "average_count": 1
  },
  "metric": {
    "name": "total_intensity"
  }
}
```

Response:

```json
{
  "task_id": "abc123",
  "state": "running",
  "message": null
}
```

### `POST /autofocus/stop`

Requests cooperative stop for the current autofocus task.

### `GET /autofocus/status`

Returns task state.

Response fields:

- `task_id`
- `state`: `idle | running | completed | failed | stopped`
- `run_id`
- `latest_event`
- `progress`
- `error`

### `GET /autofocus/result`

Returns the latest completed or terminal autofocus result.

Error semantics:

- `404`: no autofocus result exists yet

### `GET /autofocus/history`

Returns recent autofocus results kept in memory.

### `GET /config`

Returns the runtime config object.

### `POST /config`

Applies a partial runtime config patch.

Example:

```json
{
  "devices": {
    "raman": {
      "integration_time_ms": 5,
      "average_count": 2
    }
  }
}
```

## WebSocket

### `WS /ws/status`

Pushes runtime status messages. Connect once and keep the socket open while a task runs.

Current event names:

- `autofocus.started`
- `autofocus.progress`
- `autofocus.completed`
- `autofocus.failed`
- `autofocus.stopped`

Example progress payload:

```json
{
  "event": "autofocus.progress",
  "task_id": "abc123",
  "stage": "coarse",
  "z": 0.5,
  "metric_value": 228123.4,
  "completed_points": 7
}
```

## Python SDK

Main entrypoint: `raman_autofocus.sdk.client.RamanAutofocusClient`

Example:

```python
from raman_autofocus.sdk.client import RamanAutofocusClient

client = RamanAutofocusClient(base_url="http://127.0.0.1:8000")
client.get_health()
client.get_device_status()

task = client.start_autofocus(
    {
        "mode": "coarse_scan",
        "scan": {
            "z_start": -1.0,
            "z_end": 1.0,
            "step_size": 0.1,
            "settle_time_ms": 0,
        },
        "acquisition": {"integration_time_ms": 1, "average_count": 1},
        "metric": {"name": "total_intensity"},
    }
)

status = client.get_autofocus_status()
if status["state"] == "completed":
    result = client.get_autofocus_result()
```
