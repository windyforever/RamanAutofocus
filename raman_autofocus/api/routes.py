"""REST routes for stage-1 bootstrap."""

from fastapi import APIRouter, Request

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
