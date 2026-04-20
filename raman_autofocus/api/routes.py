"""REST and WebSocket routes for the autofocus backend."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request, WebSocket
from starlette.websockets import WebSocketDisconnect

from raman_autofocus.schemas.api import (
    AutofocusHistoryResponse,
    AutofocusStatusResponse,
    AutofocusTaskResponse,
    ConfigUpdateRequest,
    MessageResponse,
    RamanAcquireRequest,
    RamanAcquireResponse,
    StageMoveRequest,
    StagePositionResponse,
)
from raman_autofocus.schemas.autofocus import AutofocusRunConfig
from raman_autofocus.schemas.config import AppConfig
from raman_autofocus.schemas.state import DeviceStatusResponse, HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Simple service health probe."""
    return HealthResponse(status="ok")


@router.get("/devices/status", response_model=DeviceStatusResponse)
async def get_device_status(request: Request) -> DeviceStatusResponse:
    """Return current device connection and readiness state."""
    status = await request.app.state.device_manager.get_device_status()
    return DeviceStatusResponse.model_validate(status)


@router.post("/devices/connect", response_model=MessageResponse)
async def connect_devices(request: Request) -> MessageResponse:
    """Connect stage and Raman devices."""
    await request.app.state.device_manager.connect_all()
    return MessageResponse(message="Devices connected.")


@router.post("/devices/disconnect", response_model=MessageResponse)
async def disconnect_devices(request: Request) -> MessageResponse:
    """Disconnect stage and Raman devices."""
    await request.app.state.device_manager.disconnect_all()
    return MessageResponse(message="Devices disconnected.")


@router.get("/stage/position", response_model=StagePositionResponse)
async def get_stage_position(request: Request) -> StagePositionResponse:
    """Return the current stage position."""
    return StagePositionResponse(position=await request.app.state.device_manager.get_stage_position())


@router.post("/stage/move", response_model=StagePositionResponse)
async def move_stage(request: Request, payload: StageMoveRequest) -> StagePositionResponse:
    """Move stage to an absolute position."""
    try:
        position = await request.app.state.device_manager.move_stage_absolute(payload.z)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return StagePositionResponse(position=position)


@router.post("/raman/acquire", response_model=RamanAcquireResponse)
async def acquire_raman(request: Request, payload: RamanAcquireRequest) -> RamanAcquireResponse:
    """Acquire one averaged Raman spectrum."""
    try:
        axis, spectrum, z_position = await request.app.state.device_manager.acquire_raman(
            average_count=payload.average_count,
            integration_time_ms=payload.integration_time_ms,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return RamanAcquireResponse(
        axis=axis.tolist(),
        spectrum=spectrum.tolist(),
        z_position=z_position,
    )


@router.post("/autofocus/start", response_model=AutofocusTaskResponse, status_code=202)
async def start_autofocus(request: Request, payload: AutofocusRunConfig) -> AutofocusTaskResponse:
    """Start one autofocus task in the background."""
    return await request.app.state.autofocus_service.start(payload)


@router.post("/autofocus/stop", response_model=AutofocusTaskResponse, status_code=202)
async def stop_autofocus(request: Request) -> AutofocusTaskResponse:
    """Request autofocus stop."""
    request.app.state.autofocus_service.request_stop()
    status = request.app.state.autofocus_service.get_status()
    return AutofocusTaskResponse(
        task_id=status.task_id,
        state=status.state,
        message="Stop requested.",
    )


@router.get("/autofocus/status", response_model=AutofocusStatusResponse)
async def autofocus_status(request: Request) -> AutofocusStatusResponse:
    """Return autofocus task state."""
    return request.app.state.autofocus_service.get_status()


@router.get("/autofocus/result")
async def autofocus_result(request: Request) -> dict[str, Any]:
    """Return the latest autofocus result."""
    result = request.app.state.autofocus_service.latest_result
    if result is None:
        raise HTTPException(status_code=404, detail="No autofocus result is available.")
    return result.model_dump(mode="json")


@router.get("/autofocus/history", response_model=AutofocusHistoryResponse)
async def autofocus_history(request: Request) -> AutofocusHistoryResponse:
    """Return recent autofocus results."""
    return AutofocusHistoryResponse(items=request.app.state.autofocus_service.get_history())


@router.get("/config", response_model=AppConfig)
async def get_config(request: Request) -> AppConfig:
    """Return current runtime config."""
    return request.app.state.config


@router.post("/config", response_model=AppConfig)
async def update_config(request: Request, payload: ConfigUpdateRequest) -> AppConfig:
    """Apply a partial runtime config update."""
    current = request.app.state.config.model_dump(mode="python")
    patch = payload.model_dump(exclude_none=True)
    merged = _merge_dicts(current, patch)
    config = AppConfig.model_validate(merged)
    request.app.state.config = config
    await request.app.state.device_manager.update_config(config)
    return config


@router.websocket("/ws/status")
async def status_websocket(websocket: WebSocket) -> None:
    """Push lifecycle and progress events to connected clients."""
    manager = websocket.app.state.websocket_manager
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except RuntimeError:
        manager.disconnect(websocket)


def _merge_dicts(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_dicts(merged[key], value)
        else:
            merged[key] = value
    return merged
