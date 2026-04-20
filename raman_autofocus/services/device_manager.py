"""Device lifecycle management service."""

from __future__ import annotations

import numpy as np

from raman_autofocus.devices.hardware.raman_template import VendorRamanAcquisitionDevice
from raman_autofocus.devices.hardware.stage_template import VendorStageController
from raman_autofocus.devices.interfaces import RamanAcquisitionDevice, StageController
from raman_autofocus.devices.mocks.raman import MockRamanAcquisitionDevice
from raman_autofocus.devices.mocks.stage import MockStageController
from raman_autofocus.schemas.config import AppConfig


class DeviceManager:
    """Owns the current stage and Raman device instances."""

    def __init__(
        self,
        *,
        config: AppConfig,
        stage: StageController,
        raman: RamanAcquisitionDevice,
    ) -> None:
        self.config = config
        self.stage = stage
        self.raman = raman
        self.connected = False

    @classmethod
    def from_config(cls, config: AppConfig) -> "DeviceManager":
        """Create a device manager using mock or vendor template adapters."""
        if config.devices.stage.mock:
            stage: StageController = MockStageController(
                lower_limit=config.devices.stage.limits.lower,
                upper_limit=config.devices.stage.limits.upper,
            )
        else:
            stage = VendorStageController(
                connection_params=config.devices.stage.connection_params.model_dump(
                    mode="python"
                )
            )

        if config.devices.raman.mock:
            raman: RamanAcquisitionDevice = MockRamanAcquisitionDevice(
                integration_time_ms=config.devices.raman.integration_time_ms,
                average_count=config.devices.raman.average_count,
            )
        else:
            raman = VendorRamanAcquisitionDevice()

        return cls(config=config, stage=stage, raman=raman)

    async def connect_all(self) -> None:
        """Connect both devices and apply initial configuration."""
        await self.stage.connect()
        await self.stage.set_limits(
            lower=self.config.devices.stage.limits.lower,
            upper=self.config.devices.stage.limits.upper,
        )
        await self.raman.connect()
        await self.raman.configure_acquisition(
            integration_time_ms=self.config.devices.raman.integration_time_ms,
            average_count=self.config.devices.raman.average_count,
        )
        self.connected = True

    async def disconnect_all(self) -> None:
        """Disconnect both devices."""
        await self.raman.disconnect()
        await self.stage.disconnect()
        self.connected = False

    async def get_device_status(self) -> dict[str, dict[str, object]]:
        """Return a combined status payload."""
        return {
            "stage": await self.stage.get_status(),
            "raman": await self.raman.get_status(),
        }

    async def get_stage_position(self) -> float:
        """Return the current stage position."""
        return await self.stage.get_position()

    async def move_stage_absolute(self, z: float) -> float:
        """Move the stage to an absolute position and return the final position."""
        await self.stage.move_absolute(z)
        return await self.stage.get_position()

    async def acquire_raman(
        self,
        *,
        average_count: int,
        integration_time_ms: int | None = None,
    ) -> tuple[np.ndarray, np.ndarray, float]:
        """Acquire Raman data at the current stage position."""
        if integration_time_ms is not None:
            await self.raman.configure_acquisition(
                integration_time_ms=integration_time_ms,
                average_count=average_count,
            )
        z_position = await self.stage.get_position()
        axis, spectrum = await self.raman.acquire_average(average_count, z_position=z_position)
        return axis, spectrum, z_position

    async def update_config(self, config: AppConfig) -> AppConfig:
        """Replace the runtime config and apply relevant device settings."""
        self.config = config
        if self.connected:
            await self.stage.set_limits(
                lower=self.config.devices.stage.limits.lower,
                upper=self.config.devices.stage.limits.upper,
            )
            await self.raman.configure_acquisition(
                integration_time_ms=self.config.devices.raman.integration_time_ms,
                average_count=self.config.devices.raman.average_count,
            )
        return self.config
