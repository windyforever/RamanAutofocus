"""Template for a real stage controller implementation."""

from __future__ import annotations

from typing import Any

from raman_autofocus.devices.interfaces import StageController


class VendorStageController(StageController):
    """Template adapter to be completed with the real stage vendor API."""

    def __init__(self, connection_params: dict[str, Any] | None = None) -> None:
        self._connection_params = connection_params or {}

    async def connect(self) -> None:
        raise NotImplementedError("TODO: connect using vendor stage API.")

    async def disconnect(self) -> None:
        raise NotImplementedError("TODO: disconnect using vendor stage API.")

    async def home(self) -> None:
        raise NotImplementedError("TODO: implement stage homing.")

    async def get_position(self) -> float:
        raise NotImplementedError("TODO: query current Z position.")

    async def move_absolute(self, z: float) -> None:
        raise NotImplementedError("TODO: implement absolute Z move.")

    async def move_relative(self, dz: float) -> None:
        raise NotImplementedError("TODO: implement relative Z move.")

    async def stop(self) -> None:
        raise NotImplementedError("TODO: implement emergency stop.")

    async def is_busy(self) -> bool:
        raise NotImplementedError("TODO: query motion state.")

    async def set_limits(self, lower: float, upper: float) -> None:
        raise NotImplementedError("TODO: wire stage software limits.")

    async def get_status(self) -> dict[str, Any]:
        raise NotImplementedError("TODO: expose vendor stage status snapshot.")
