"""Runtime state schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Service health model."""

    model_config = ConfigDict(extra="forbid")

    status: str


class DeviceSnapshot(BaseModel):
    """Normalized device status snapshot."""

    model_config = ConfigDict(extra="allow")

    connected: bool
    mode: str


class DeviceStatusResponse(BaseModel):
    """Combined stage and Raman device status."""

    model_config = ConfigDict(extra="forbid")

    stage: DeviceSnapshot
    raman: DeviceSnapshot
