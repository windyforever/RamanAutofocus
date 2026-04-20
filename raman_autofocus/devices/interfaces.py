"""Abstract device protocols."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import numpy as np


class StageController(ABC):
    """Abstract interface for Z-axis motion stages."""

    @abstractmethod
    async def connect(self) -> None:
        """Connect to the device."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the device."""

    @abstractmethod
    async def home(self) -> None:
        """Move the stage to its home position."""

    @abstractmethod
    async def get_position(self) -> float:
        """Return current Z position."""

    @abstractmethod
    async def move_absolute(self, z: float) -> None:
        """Move stage to an absolute Z position."""

    @abstractmethod
    async def move_relative(self, dz: float) -> None:
        """Move stage by a relative offset."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop the current motion."""

    @abstractmethod
    async def is_busy(self) -> bool:
        """Return whether the device is moving."""

    @abstractmethod
    async def set_limits(self, lower: float, upper: float) -> None:
        """Update software motion limits."""

    @abstractmethod
    async def get_status(self) -> dict[str, Any]:
        """Return device status snapshot."""


class RamanAcquisitionDevice(ABC):
    """Abstract interface for Raman acquisition hardware."""

    @abstractmethod
    async def connect(self) -> None:
        """Connect to the device."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the device."""

    @abstractmethod
    async def configure_acquisition(
        self, integration_time_ms: int, average_count: int = 1
    ) -> None:
        """Apply acquisition settings."""

    @abstractmethod
    async def acquire_spectrum(
        self, z_position: float | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        """Acquire a single spectrum and its spectral axis."""

    @abstractmethod
    async def acquire_average(
        self, n: int, z_position: float | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        """Acquire and average multiple spectra."""

    @abstractmethod
    async def start_stream(self) -> None:
        """Start streaming mode."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop acquisition or streaming."""

    @abstractmethod
    async def get_status(self) -> dict[str, Any]:
        """Return device status snapshot."""
