"""Mock stage implementation."""

from __future__ import annotations

import asyncio

from raman_autofocus.devices.interfaces import StageController


class MockStageController(StageController):
    """In-memory stage controller that simulates motion and bounds checks."""

    def __init__(
        self,
        *,
        lower_limit: float = -10.0,
        upper_limit: float = 10.0,
        movement_delay_s: float = 0.01,
    ) -> None:
        self._connected = False
        self._busy = False
        self._position = 0.0
        self._lower_limit = lower_limit
        self._upper_limit = upper_limit
        self._movement_delay_s = movement_delay_s

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False
        self._busy = False

    async def home(self) -> None:
        await self.move_absolute(0.0)

    async def get_position(self) -> float:
        return self._position

    async def move_absolute(self, z: float) -> None:
        self._ensure_connected()
        self._ensure_within_limits(z)
        self._busy = True
        await asyncio.sleep(self._movement_delay_s)
        self._position = z
        self._busy = False

    async def move_relative(self, dz: float) -> None:
        await self.move_absolute(self._position + dz)

    async def stop(self) -> None:
        self._busy = False

    async def is_busy(self) -> bool:
        return self._busy

    async def set_limits(self, lower: float, upper: float) -> None:
        if lower >= upper:
            raise ValueError("Lower limit must be smaller than upper limit.")
        self._lower_limit = lower
        self._upper_limit = upper
        self._ensure_within_limits(self._position)

    async def get_status(self) -> dict[str, object]:
        return {
            "connected": self._connected,
            "busy": self._busy,
            "position": self._position,
            "limits": {
                "lower": self._lower_limit,
                "upper": self._upper_limit,
            },
            "mode": "mock",
        }

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("Stage is not connected.")

    def _ensure_within_limits(self, z: float) -> None:
        if not self._lower_limit <= z <= self._upper_limit:
            raise ValueError(
                f"Requested position {z} is outside limits "
                f"[{self._lower_limit}, {self._upper_limit}]."
            )
