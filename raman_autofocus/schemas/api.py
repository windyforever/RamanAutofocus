"""Schemas for Stage 3 REST and WebSocket APIs."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from raman_autofocus.schemas.autofocus import AutofocusResult
from raman_autofocus.schemas.config import AppConfig


class MessageResponse(BaseModel):
    """Simple message wrapper."""

    model_config = ConfigDict(extra="forbid")

    message: str


class StageMoveRequest(BaseModel):
    """Move the stage to an absolute Z position."""

    model_config = ConfigDict(extra="forbid")

    z: float


class StagePositionResponse(BaseModel):
    """Return current stage position."""

    model_config = ConfigDict(extra="forbid")

    position: float


class RamanAcquireRequest(BaseModel):
    """Acquire Raman data using optional runtime overrides."""

    model_config = ConfigDict(extra="forbid")

    integration_time_ms: int | None = Field(default=None, ge=1)
    average_count: int = Field(default=1, ge=1)


class RamanAcquireResponse(BaseModel):
    """Return one acquired spectrum."""

    model_config = ConfigDict(extra="forbid")

    axis: list[float]
    spectrum: list[float]
    z_position: float


class AutofocusTaskResponse(BaseModel):
    """Start or stop task acknowledgement."""

    model_config = ConfigDict(extra="forbid")

    task_id: str | None = None
    state: Literal["idle", "running", "completed", "failed", "stopped"]
    message: str | None = None


class AutofocusStatusResponse(BaseModel):
    """Current autofocus task state."""

    model_config = ConfigDict(extra="forbid")

    task_id: str | None = None
    state: Literal["idle", "running", "completed", "failed", "stopped"]
    run_id: str | None = None
    latest_event: str | None = None
    progress: float = 0.0
    error: str | None = None


class AutofocusHistoryResponse(BaseModel):
    """Historical autofocus results."""

    model_config = ConfigDict(extra="forbid")

    items: list[AutofocusResult]


class ConfigUpdateRequest(BaseModel):
    """Partial runtime config update."""

    model_config = ConfigDict(extra="forbid")

    app: dict[str, Any] | None = None
    devices: dict[str, Any] | None = None
    autofocus: dict[str, Any] | None = None


class ConfigResponse(BaseModel):
    """Current runtime application config."""

    model_config = ConfigDict(extra="forbid")

    config: AppConfig
