"""Schemas for autofocus runtime requests and results."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from raman_autofocus.schemas.config import (
    MetricSettings,
    PreprocessingSettings,
    ScanSettings,
)


class AcquisitionSettings(BaseModel):
    """Acquisition timing and retry behavior."""

    model_config = ConfigDict(extra="forbid")

    integration_time_ms: int = Field(default=100, ge=1)
    average_count: int = Field(default=1, ge=1)
    retry_count: int = Field(default=0, ge=0)
    on_error: Literal["abort", "skip"] = "abort"


class PeakRefinementSettings(BaseModel):
    """Peak finding or refinement strategy."""

    model_config = ConfigDict(extra="forbid")

    method: Literal["argmax", "smoothed_argmax", "parabolic"] = "argmax"
    smoothing_window: int = Field(default=5, ge=3)


class StorageSettings(BaseModel):
    """Filesystem persistence options for autofocus runs."""

    model_config = ConfigDict(extra="forbid")

    base_dir: str = "storage/runs"
    save_spectra: bool = True


class AutofocusRunConfig(BaseModel):
    """Full runtime configuration for one autofocus run."""

    model_config = ConfigDict(extra="forbid")

    mode: Literal["coarse_scan", "coarse_to_fine"] = "coarse_scan"
    scan: ScanSettings = Field(default_factory=ScanSettings)
    acquisition: AcquisitionSettings = Field(default_factory=AcquisitionSettings)
    metric: MetricSettings = Field(default_factory=MetricSettings)
    preprocessing: PreprocessingSettings = Field(default_factory=PreprocessingSettings)
    peak_refinement: PeakRefinementSettings = Field(default_factory=PeakRefinementSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)


class ScanPointRecord(BaseModel):
    """Per-point scan result with artifact references."""

    model_config = ConfigDict(extra="forbid")

    index: int
    stage: str
    z: float
    metric_value: float | None = None
    attempts: int = 1
    raw_spectrum_path: str | None = None
    processed_spectrum_path: str | None = None
    error: str | None = None


class AutofocusResult(BaseModel):
    """Result payload produced by one autofocus run."""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    status: Literal["completed", "failed", "stopped"]
    best_z: float | None = None
    best_metric_value: float | None = None
    scan_points: list[ScanPointRecord] = Field(default_factory=list)
    elapsed_time_s: float
    output_dir: str
    algorithm: dict[str, Any] = Field(default_factory=dict)
    device_snapshot: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None

    @model_validator(mode="after")
    def validate_best_point(self) -> "AutofocusResult":
        if self.status == "completed" and self.best_z is None:
            raise ValueError("Completed autofocus results must include best_z.")
        return self
