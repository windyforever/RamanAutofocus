"""Minimal runnable example for stage-1 mock mode."""

from __future__ import annotations

import asyncio

from raman_autofocus.schemas.config import AppConfig
from raman_autofocus.services.device_manager import DeviceManager


async def main() -> None:
    """Connect mock devices and print their status."""
    manager = DeviceManager.from_config(AppConfig())
    await manager.connect_all()
    try:
        print(await manager.get_device_status())
    finally:
        await manager.disconnect_all()


if __name__ == "__main__":
    asyncio.run(main())
