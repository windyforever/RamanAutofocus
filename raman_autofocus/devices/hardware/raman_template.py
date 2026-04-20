"""Template for a real Raman acquisition implementation."""

from __future__ import annotations

from typing import Any

import numpy as np

from raman_autofocus.devices.interfaces import RamanAcquisitionDevice


class VendorRamanAcquisitionDevice(RamanAcquisitionDevice):
    """Template adapter to be completed with the real Raman device API."""

    def __init__(self, connection_params: dict[str, Any] | None = None) -> None:
        self._connection_params = connection_params or {}

    async def connect(self) -> None:
        raise NotImplementedError("TODO: connect using vendor Raman API.")

    async def disconnect(self) -> None:
        raise NotImplementedError("TODO: disconnect using vendor Raman API.")

    async def configure_acquisition(
        self, integration_time_ms: int, average_count: int = 1
    ) -> None:
        raise NotImplementedError("TODO: configure vendor acquisition parameters.")

    async def acquire_spectrum(
        self, z_position: float | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        raise NotImplementedError("TODO: acquire one Raman spectrum.")

    async def acquire_average(
        self, n: int, z_position: float | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        raise NotImplementedError("TODO: implement averaged acquisition.")

    async def start_stream(self) -> None:
        raise NotImplementedError("TODO: implement streaming mode if supported.")

    async def stop(self) -> None:
        raise NotImplementedError("TODO: stop acquisition or stream.")

    async def get_status(self) -> dict[str, Any]:
        raise NotImplementedError("TODO: expose vendor Raman status snapshot.")
