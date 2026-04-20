"""Device lifecycle management service."""

from __future__ import annotations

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

    @classmethod
    def from_config(cls, config: AppConfig) -> "DeviceManager":
        """Create a device manager using mock or vendor template adapters."""
        if config.devices.stage.mock:
            stage: StageController = MockStageController(
                lower_limit=config.devices.stage.limits.lower,
                upper_limit=config.devices.stage.limits.upper,
            )
        else:
            stage = VendorStageController()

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

    async def disconnect_all(self) -> None:
        """Disconnect both devices."""
        await self.raman.disconnect()
        await self.stage.disconnect()

    async def get_device_status(self) -> dict[str, dict[str, object]]:
        """Return a combined status payload."""
        return {
            "stage": await self.stage.get_status(),
            "raman": await self.raman.get_status(),
        }
