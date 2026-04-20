"""Service-layer wrapper for running autofocus jobs."""

from __future__ import annotations

import asyncio

from raman_autofocus.core.autofocus import AutofocusEngine
from raman_autofocus.schemas.autofocus import AutofocusResult, AutofocusRunConfig
from raman_autofocus.services.device_manager import DeviceManager
from raman_autofocus.storage.filesystem import FileSystemRunStorage


class AutofocusService:
    """Owns one cooperative autofocus task and its latest result."""

    def __init__(self, device_manager: DeviceManager) -> None:
        self.device_manager = device_manager
        self._stop_event = asyncio.Event()
        self._latest_result: AutofocusResult | None = None

    @property
    def latest_result(self) -> AutofocusResult | None:
        """Return the most recent autofocus result."""
        return self._latest_result

    async def run(self, config: AutofocusRunConfig) -> AutofocusResult:
        """Execute autofocus using the current devices."""
        self._stop_event = asyncio.Event()
        engine = AutofocusEngine(
            stage=self.device_manager.stage,
            raman=self.device_manager.raman,
            storage=FileSystemRunStorage(config.storage.base_dir),
        )
        self._latest_result = await engine.run(config, stop_event=self._stop_event)
        return self._latest_result

    def request_stop(self) -> None:
        """Request a cooperative stop for the current autofocus job."""
        self._stop_event.set()
