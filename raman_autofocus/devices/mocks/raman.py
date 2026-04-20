"""Mock Raman device implementation."""

from __future__ import annotations

import asyncio

import numpy as np

from raman_autofocus.devices.interfaces import RamanAcquisitionDevice


class MockRamanAcquisitionDevice(RamanAcquisitionDevice):
    """Synthetic Raman device whose signal peaks around a configurable focus."""

    def __init__(
        self,
        *,
        z_focus_true: float = 0.0,
        axis_start: float = 200.0,
        axis_end: float = 2000.0,
        num_points: int = 1801,
        integration_time_ms: int = 100,
        average_count: int = 1,
        focus_sigma: float = 1.2,
        noise_sigma: float = 8.0,
        seed: int = 7,
    ) -> None:
        self._connected = False
        self._streaming = False
        self._z_focus_true = z_focus_true
        self._integration_time_ms = integration_time_ms
        self._average_count = average_count
        self._focus_sigma = focus_sigma
        self._noise_sigma = noise_sigma
        self._rng = np.random.default_rng(seed)
        self._axis = np.linspace(axis_start, axis_end, num_points, dtype=float)
        self._peaks = (
            (520.0, 18.0, 550.0),
            (1002.0, 25.0, 900.0),
            (1585.0, 32.0, 700.0),
        )

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False
        self._streaming = False

    async def configure_acquisition(
        self, integration_time_ms: int, average_count: int = 1
    ) -> None:
        self._integration_time_ms = integration_time_ms
        self._average_count = average_count

    async def acquire_spectrum(
        self, z_position: float | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        self._ensure_connected()
        await asyncio.sleep(self._integration_time_ms / 1000.0)
        z = 0.0 if z_position is None else z_position
        scale = float(
            np.exp(-((z - self._z_focus_true) ** 2) / (2.0 * self._focus_sigma**2))
        )
        baseline = 50.0 + 5.0 * np.sin(self._axis / 200.0)
        spectrum = baseline.copy()
        for center, width, amplitude in self._peaks:
            spectrum += scale * amplitude * np.exp(
                -((self._axis - center) ** 2) / (2.0 * width**2)
            )
        if self._noise_sigma > 0:
            spectrum += self._rng.normal(0.0, self._noise_sigma, self._axis.shape)
        spectrum = np.clip(spectrum, a_min=0.0, a_max=None)
        return self._axis.copy(), spectrum.astype(float, copy=False)

    async def acquire_average(
        self, n: int, z_position: float | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        self._ensure_connected()
        if n <= 0:
            raise ValueError("Average count must be positive.")
        samples = []
        axis = self._axis.copy()
        for _ in range(n):
            axis, spectrum = await self.acquire_spectrum(z_position=z_position)
            samples.append(spectrum)
        return axis, np.mean(np.stack(samples, axis=0), axis=0)

    async def start_stream(self) -> None:
        self._ensure_connected()
        self._streaming = True

    async def stop(self) -> None:
        self._streaming = False

    async def get_status(self) -> dict[str, object]:
        return {
            "connected": self._connected,
            "streaming": self._streaming,
            "integration_time_ms": self._integration_time_ms,
            "average_count": self._average_count,
            "mode": "mock",
        }

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("Raman device is not connected.")
