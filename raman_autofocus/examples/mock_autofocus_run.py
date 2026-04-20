"""Run one autofocus job with mock hardware."""

from __future__ import annotations

import asyncio

from raman_autofocus.schemas.autofocus import AutofocusRunConfig
from raman_autofocus.schemas.config import AppConfig
from raman_autofocus.services.autofocus_service import AutofocusService
from raman_autofocus.services.device_manager import DeviceManager


async def main() -> None:
    """Execute a mock autofocus run and print the best focus result."""
    config = AppConfig()
    manager = DeviceManager.from_config(config)
    await manager.connect_all()
    try:
        service = AutofocusService(manager)
        result = await service.run(
            AutofocusRunConfig.model_validate(
                {
                    "mode": "coarse_to_fine",
                    "scan": {
                        "z_start": -2.0,
                        "z_end": 2.0,
                        "coarse_step_size": 0.5,
                        "fine_step_size": 0.1,
                        "settle_time_ms": 0,
                    },
                    "acquisition": {
                        "integration_time_ms": config.devices.raman.integration_time_ms,
                        "average_count": config.devices.raman.average_count,
                    },
                    "metric": {"name": "total_intensity"},
                }
            )
        )
        print(
            {
                "run_id": result.run_id,
                "status": result.status,
                "best_z": result.best_z,
                "best_metric_value": result.best_metric_value,
                "output_dir": result.output_dir,
            }
        )
    finally:
        await manager.disconnect_all()


if __name__ == "__main__":
    asyncio.run(main())
