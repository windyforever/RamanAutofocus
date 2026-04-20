# Hardware Integration

This project already separates real hardware integration from autofocus business logic. When you provide vendor documentation, the goal is to fill in adapter templates instead of rewriting the core system.

## Where To Integrate

### Stage

Use:

- [stage_template.py](<c:\XJTU\自动对焦\raman_autofocus\devices\hardware\stage_template.py:1>)
- [interfaces.py](<c:\XJTU\自动对焦\raman_autofocus\devices\interfaces.py:1>)

The real stage adapter must implement:

- `connect()`
- `disconnect()`
- `home()`
- `get_position()`
- `move_absolute(z)`
- `move_relative(dz)`
- `stop()`
- `is_busy()`
- `set_limits(lower, upper)`
- `get_status()`

### Raman Device

Use:

- [raman_template.py](<c:\XJTU\自动对焦\raman_autofocus\devices\hardware\raman_template.py:1>)
- [interfaces.py](<c:\XJTU\自动对焦\raman_autofocus\devices\interfaces.py:1>)

The real Raman adapter must implement:

- `connect()`
- `disconnect()`
- `configure_acquisition(integration_time_ms, average_count)`
- `acquire_spectrum(z_position=None)`
- `acquire_average(n, z_position=None)`
- `start_stream()`
- `stop()`
- `get_status()`

## How To Map Vendor Documentation

### Step 1: Extract the device lifecycle calls

From vendor docs, identify:

- library initialization
- device enumeration
- connection/open handle calls
- close/dispose calls
- status query calls

Map those into `connect`, `disconnect`, and `get_status`.

### Step 2: Extract motion or acquisition primitives

For the stage:

- absolute move command
- relative move command
- current position readback
- busy/ready polling
- stop command
- limit configuration support, if any

For the Raman device:

- integration/exposure configuration
- acquisition trigger
- spectrum axis retrieval
- raw intensity retrieval
- acquisition averaging support, if vendor provides it

### Step 3: Normalize outputs

The rest of the system expects:

- stage positions as `float`
- spectral axis as `numpy.ndarray`
- spectral intensity as `numpy.ndarray`
- device status as plain dictionaries

Do conversion inside the adapter so the rest of the app stays vendor-neutral.

### Step 4: Keep safety checks in both places

Even if the real stage has hardware limits, keep software limit checks active in config and service layers. That gives:

- early rejection in API calls
- safer mock/real parity
- clearer logs during failures

### Step 5: Preserve async-friendly boundaries

If a vendor library is synchronous or blocking:

- keep the adapter API `async`
- wrap blocking calls using thread offloading when needed
- do not move blocking vendor logic into FastAPI routes

## Current TANGO Mapping

Based on `TANGO_DLL_Documentation_EN_171019.pdf`, the current stage adapter mapping is:

- `connect()` -> `LSX_CreateLSID`, `LSX_ConnectSimple`
- `disconnect()` -> `LSX_Disconnect`, `LSX_FreeLSID`
- `get_position()` -> `LSX_GetPosSingleAxis`
- `move_absolute(z)` -> `LSX_MoveAbsSingleAxis`
- `move_relative(dz)` -> `LSX_MoveRelSingleAxis`
- `stop()` -> `LSX_StopAxes`
- `is_busy()` -> `LSX_GetStatusAxis`
- `set_limits(lower, upper)` -> `LSX_SetLimit`, `LSX_SetLimitControl`
- `get_status()` -> `LSX_GetStatus`, `LSX_GetStatusAxis`, `LSX_GetError`

Not mapped yet because hardware details still need confirmation:

- `home()` / calibration strategy
  - likely `LSX_Calibrate` or `LSX_CalibrateEx`
  - requires confirmation of limit-switch wiring and safe homing behavior
- advanced controller configuration
  - `SetPitch`, `SetGear`, `SetDimensions`, `SetActiveAxes`, `SetAxisDirection`
- switch polarity and switch activation setup
  - `SetSwitchActive`, `SetSwitchPolarity`

For the first real hardware bring-up, we should start with `connect`, `get_position`, `move_absolute`, `stop`, and `set_limits`, then only add calibration once the stage wiring and reference-switch behavior are confirmed.

## Recommended TANGO Config Shape

The stage config now supports a structured TANGO section under `devices.stage.connection_params`:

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

Meaning of the fields:

- `dll_path`: path to `Tango_DLL.dll`
- `interface_type`: use `1` for explicit COM-port connection
- `com_name`: serial port such as `COM5`
- `baud_rate`: controller baud rate, usually `57600` for RS232 workflows in the vendor docs
- `axis`: which controller axis maps to autofocus Z, from `1` to `4`
- `show_protocol`: whether to show the vendor protocol/debug window
- `move_timeout_ms`: timeout passed to `WaitForAxisStop`

## First Bring-Up Checklist

Before attempting the first live move:

1. Confirm the configured `dll_path` exists on the target Windows machine.
2. Confirm the controller is reachable on the configured `com_name`, or switch to the vendor-supported auto-connect mode only if you know that is safe for your setup.
3. Confirm `axis` really maps to autofocus Z.
4. Set narrow software limits for the first session.
5. Test in this order:
   - connect
   - read current position
   - perform a very small relative move
   - stop
   - read position again
6. Do not enable homing/calibration until limit-switch behavior is verified on the actual stage.

## Minimal DLL Diagnostic

Before trying a live controller connection, run:

```bash
python scripts/tango_stage_diagnose.py
```

Expected outcome:

- the script finds the bundled or configured `Tango_DLL.dll`
- the DLL loads successfully in the current Python interpreter
- the DLL version string is returned

This is a safe first check because it does not send stage motion commands.
If `com_name` is configured, the diagnostic can also attempt `CreateLSID -> ConnectSimple -> GetStatus/GetPosSingleAxis -> Disconnect` without issuing motion commands.

## Recommended Integration Workflow

1. Implement the vendor adapter methods in the template files.
2. Add a small adapter-specific test using vendor stubs or a simulator if available.
3. Switch config from `mock: true` to `mock: false`.
4. Verify `POST /devices/connect`, `GET /devices/status`, `GET /stage/position`, and `POST /raman/acquire`.
5. Run a narrow autofocus scan before attempting larger ranges.

## What To Provide Next

To finish real hardware integration cleanly, provide:

- stage API docs path or command reference
- Raman device API docs path or SDK examples
- connection parameters required by each device
- expected spectrum format
- target Raman peak windows for scoring
- any mechanical safety constraints for Z travel

Once those are available, the next implementation step is to replace the `NotImplementedError` sections in the hardware templates and add vendor-specific tests.
