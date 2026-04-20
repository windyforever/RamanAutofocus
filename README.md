# Raman Autofocus

`Raman Autofocus` is a Python backend project for autofocus driven by Raman spectra instead of image sharpness. It is designed as an engineering-ready system that can run in mock mode today and accept real stage and Raman hardware adapters later.

## Current Scope

Implemented through Stage 4:

- project scaffold and modular package layout
- device abstraction layer with mock hardware and vendor templates
- autofocus core with coarse scan and coarse-to-fine scan
- preprocessing and pluggable focus metrics
- run artifact persistence
- FastAPI REST API and WebSocket status broadcast
- Python SDK for external callers
- unit and integration tests, including error scenarios
- architecture, API, and hardware integration documentation

## Installation

```bash
python -m pip install -e .[dev]
```

## Run The Server

```bash
uvicorn raman_autofocus.main:app --reload
```

Default address: `http://127.0.0.1:8000`

## Mock Mode

The default config uses mock devices, so the backend can run without real hardware.

Useful examples:

```bash
python -m raman_autofocus.examples.mock_bootstrap
python -m raman_autofocus.examples.mock_autofocus_run
```

## Main API Surface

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

See [API_REFERENCE.md](<c:\XJTU\自动对焦\API_REFERENCE.md:1>) for request/response details.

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

## Tests

```bash
pytest -q
```

## More Docs

- [ARCHITECTURE.md](<c:\XJTU\自动对焦\ARCHITECTURE.md:1>)
- [API_REFERENCE.md](<c:\XJTU\自动对焦\API_REFERENCE.md:1>)
- [HARDWARE_INTEGRATION.md](<c:\XJTU\自动对焦\HARDWARE_INTEGRATION.md:1>)

## TANGO Stage Notes

To prepare for a real TANGO-controlled stage, update `config/defaults.yaml` like this:

```yaml
devices:
  stage:
    mock: false
    connection_params:
      dll_path: "C:/Vendor/Tango_DLL.dll"
      interface_type: 1
      com_name: "COM5"
      baud_rate: 57600
      axis: 3
      show_protocol: false
      move_timeout_ms: 10000
```

Current real-stage scaffold supports connection, Z readback, absolute/relative move, stop, software limits, and status. Homing/calibration still needs confirmation of your actual limit-switch setup before we wire it in.

Before first real TANGO bring-up, confirm:

- `dll_path` points to an existing `Tango_DLL.dll`
- `com_name` matches the controller COM port when `interface_type: 1`
- `axis` matches the physical Z axis, from `1` to `4`
- software limits are conservative for the first motion test

Minimal DLL preflight:

```bash
python scripts/tango_stage_diagnose.py
```

This script does not move the stage. It only resolves the configured or bundled DLL, checks architecture compatibility, and reads the DLL version string.
If `devices.stage.connection_params.com_name` is configured, it will also try a non-motion controller connection probe.
