"""Configuration schemas for the autofocus backend."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AppSettings(BaseModel):
    """Application server configuration."""

    model_config = ConfigDict(extra="forbid")

    name: str = "Raman Autofocus"
    host: str = "127.0.0.1"
    port: int = 8000


class AxisLimits(BaseModel):
    """Software safety bounds for Z-axis movement."""

    model_config = ConfigDict(extra="forbid")

    lower: float = -10.0
    upper: float = 10.0

    @model_validator(mode="after")
    def validate_range(self) -> "AxisLimits":
        if self.lower >= self.upper:
            raise ValueError("Axis lower limit must be smaller than upper limit.")
        return self


class TangoStageConnectionParams(BaseModel):
    """Structured connection parameters for a TANGO-controlled stage."""

    model_config = ConfigDict(extra="forbid")

    dll_path: str | None = None
    interface_type: int = 1
    com_name: str | None = None
    baud_rate: int = Field(default=57600, ge=1)
    axis: int = Field(default=3, ge=1, le=4)
    show_protocol: bool = False
    move_timeout_ms: int = Field(default=10000, ge=0)


class StageSettings(BaseModel):
    """Stage driver and motion settings."""

    model_config = ConfigDict(extra="forbid")

    mock: bool = True
    settle_time_ms: int = Field(default=100, ge=0)
    connection_params: TangoStageConnectionParams = Field(
        default_factory=TangoStageConnectionParams
    )
    limits: AxisLimits = Field(default_factory=AxisLimits)


class RamanSettings(BaseModel):
    """Raman device acquisition settings."""

    model_config = ConfigDict(extra="forbid")

    mock: bool = True
    integration_time_ms: int = Field(default=100, ge=1)
    average_count: int = Field(default=1, ge=1)


class DeviceSettings(BaseModel):
    """Top-level device settings."""

    model_config = ConfigDict(extra="forbid")

    stage: StageSettings = Field(default_factory=StageSettings)
    raman: RamanSettings = Field(default_factory=RamanSettings)


class ScanSettings(BaseModel):
    """Autofocus scan range and timing settings."""

    model_config = ConfigDict(extra="forbid")

    z_start: float = -3.0
    z_end: float = 3.0
    step_size: float = Field(default=0.2, gt=0)
    coarse_step_size: float = Field(default=0.5, gt=0)
    fine_step_size: float = Field(default=0.1, gt=0)
    settle_time_ms: int = Field(default=100, ge=0)

    @model_validator(mode="after")
    def validate_scan_range(self) -> "ScanSettings":
        if self.z_start >= self.z_end:
            raise ValueError("z_start must be smaller than z_end.")
        return self


class MetricSettings(BaseModel):
    """Focus metric selection settings."""

    model_config = ConfigDict(extra="forbid")

    name: str = "total_intensity"
    parameters: dict[str, float | int | str | bool] = Field(default_factory=dict)


class PreprocessingSettings(BaseModel):
    """Preprocessing pipeline toggle and placeholder parameters."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    crop_min: float | None = None
    crop_max: float | None = None
    savgol_window_length: int | None = None
    savgol_polyorder: int | None = None
    baseline_correction: bool = False
    normalize: bool = False


class AutofocusSettings(BaseModel):
    """Autofocus stage-1 configuration."""

    model_config = ConfigDict(extra="forbid")

    mode: str = "coarse_scan"
    scan: ScanSettings = Field(default_factory=ScanSettings)
    metric: MetricSettings = Field(default_factory=MetricSettings)
    preprocessing: PreprocessingSettings = Field(default_factory=PreprocessingSettings)


class AppConfig(BaseModel):
    """Root configuration model."""

    model_config = ConfigDict(extra="forbid")

    app: AppSettings = Field(default_factory=AppSettings)
    devices: DeviceSettings = Field(default_factory=DeviceSettings)
    autofocus: AutofocusSettings = Field(default_factory=AutofocusSettings)
