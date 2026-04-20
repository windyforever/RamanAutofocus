# Architecture

## Overview

`Raman Autofocus` is organized as a layered Python backend so autofocus logic, hardware adapters, API delivery, and external integrations evolve independently.

Current layers:

- `core/`: autofocus engine, preprocessing, focus metrics, peak refinement, config loading helpers
- `devices/`: stage and Raman abstractions, mock devices, vendor adapter templates
- `services/`: device lifecycle orchestration and autofocus task/session management
- `api/`: FastAPI REST endpoints and WebSocket broadcast plumbing
- `schemas/`: Pydantic models for config, runtime requests, status, and results
- `storage/`: filesystem persistence for run outputs
- `sdk/`: lightweight Python client for external software
- `tests/`: unit and mock integration coverage

## Responsibilities

### `core/`

Owns the domain behavior.

- `autofocus.py`: coordinates Z scan, acquisition retries, scoring, persistence, and final best-focus move
- `metrics.py`: pluggable focus metric strategies
- `preprocessing.py`: configurable spectrum preprocessing pipeline
- `peak_refinement.py`: best-point selection and parabolic refinement
- `config_loader.py`: YAML loading plus simple environment overrides

This layer should not depend on FastAPI or vendor-specific APIs.

### `devices/`

Owns hardware abstraction.

- `interfaces.py`: `StageController` and `RamanAcquisitionDevice`
- `mocks/`: development and CI-safe simulation devices
- `hardware/`: vendor templates where real API calls will be added later

Business logic talks only to these interfaces so hardware changes stay localized.

### `services/`

Owns application orchestration.

- `DeviceManager`: connects/disconnects devices, applies runtime config, exposes simple control helpers
- `AutofocusService`: background task lifecycle, latest result/history, cooperative stop, event emission

Services bridge API requests to the core layer without moving domain logic into routes.

### `api/`

Owns transport delivery.

- `routes.py`: REST handlers and `/ws/status`
- `websocket_manager.py`: connected-client tracking and broadcast

Routes should stay thin: validate input, call services, map exceptions to HTTP semantics.

### `schemas/`

Owns stable data contracts.

- config models
- autofocus runtime config/result models
- API request/response models
- state snapshots

This layer is the main compatibility surface for frontend and SDK consumers.

### `storage/`

Owns run artifact persistence.

Current implementation writes:

- `config_snapshot.json`
- `result.json`
- `scan_points.csv`
- `metrics_plot_data.csv`
- `spectra/*.npy`

Future backends can replace this with database or object storage implementations if needed.

## Runtime Flow

1. FastAPI app starts and creates `DeviceManager`, `AutofocusService`, and `WebSocketManager`.
2. `DeviceManager` connects mock or real devices and applies runtime settings.
3. REST client starts autofocus with `AutofocusRunConfig`.
4. `AutofocusService` spawns a background task and emits `autofocus.started`.
5. `AutofocusEngine` scans Z positions, acquires spectra, preprocesses them, scores them, and persists outputs.
6. Progress events flow back through `AutofocusService` to WebSocket clients.
7. Final result is stored, the stage moves to the best focus, and `autofocus.completed` or `autofocus.failed` is emitted.

## Extension Points

The codebase is already shaped for these next steps:

- new autofocus search modes in `core/autofocus.py`
- new focus metrics in `core/metrics.py`
- new preprocessing steps in `core/preprocessing.py`
- vendor integrations in `devices/hardware/*.py`
- richer task/session persistence in `services/autofocus_service.py`
- GUI or supervisory software via REST, WebSocket, or `sdk/client.py`

## Current Boundaries

Current implementation is intentionally conservative:

- task pause/resume is not implemented yet
- event history is in-memory only
- runtime config persistence is process-local
- hardware templates are placeholders until vendor docs are mapped in

Those are good next increments because the surrounding architecture already isolates them.
