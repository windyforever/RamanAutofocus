"""TANGO-based real stage controller implementation skeleton."""

from __future__ import annotations

import asyncio
import ctypes
from ctypes import byref, c_bool, c_char_p, c_double, c_int, create_string_buffer
from pathlib import Path
from typing import Any

from raman_autofocus.devices.interfaces import StageController


class TangoDllError(RuntimeError):
    """Raised when the TANGO DLL reports a controller or transport error."""

    _ERROR_MESSAGES: dict[int, str] = {
        4004: "Unknown interface type",
        4005: "Error while initializing interface",
        4006: "No connection with controller",
        4007: "Timeout while reading from interface",
        4008: "Error during command transmission to Tango controller",
        4009: "Command aborted",
        4010: "Command is not supported by Tango controller",
        4011: "Manual joystick mode switched on",
        4012: "No move command possible because manual joystick is enabled",
        4013: "Closed loop controller timeout",
        4015: "Limit switch activated in travel direction",
        4016: "Repeated vector start",
        4017: "Error while calibrating",
        4101: "No valid axis name",
        4104: "Invalid instruction",
        4105: "Number is not inside allowed range",
        4106: "Wrong number of parameters",
        4112: "Limit switch active",
        4113: "Function not executable because encoder detected",
    }

    @classmethod
    def from_code(cls, code: int, function_name: str) -> "TangoDllError":
        """Build a readable DLL error from a known code."""
        detail = cls._ERROR_MESSAGES.get(code, "Unknown TANGO DLL error")
        return cls(f"{function_name} failed with error code {code}: {detail}.")


class TangoDllBinding:
    """Thin wrapper around the Marzhauser TANGO DLL."""

    def __init__(self, dll_path: str | Path) -> None:
        self.dll_path = str(dll_path)
        self._dll = ctypes.WinDLL(self.dll_path)

    def create_lsid(self) -> int:
        lsid = c_int()
        self._check(self._dll.LSX_CreateLSID(byref(lsid)), "LSX_CreateLSID")
        return int(lsid.value)

    def connect_simple(
        self,
        lsid: int,
        interface_type: int,
        com_name: str | None,
        baud_rate: int,
        show_protocol: bool,
    ) -> int:
        encoded = com_name.encode("ascii") if com_name else None
        return self._check(
            self._dll.LSX_ConnectSimple(
                c_int(lsid),
                c_int(interface_type),
                c_char_p(encoded),
                c_int(baud_rate),
                c_bool(show_protocol),
            ),
            "LSX_ConnectSimple",
        )

    def disconnect(self, lsid: int) -> int:
        return self._check(self._dll.LSX_Disconnect(c_int(lsid)), "LSX_Disconnect")

    def free_lsid(self, lsid: int) -> int:
        return self._check(self._dll.LSX_FreeLSID(c_int(lsid)), "LSX_FreeLSID")

    def move_abs_single_axis(self, lsid: int, axis: int, value: float, wait: bool) -> int:
        return self._check(
            self._dll.LSX_MoveAbsSingleAxis(
                c_int(lsid),
                c_int(axis),
                c_double(value),
                c_bool(wait),
            ),
            "LSX_MoveAbsSingleAxis",
        )

    def move_rel_single_axis(self, lsid: int, axis: int, value: float, wait: bool) -> int:
        return self._check(
            self._dll.LSX_MoveRelSingleAxis(
                c_int(lsid),
                c_int(axis),
                c_double(value),
                c_bool(wait),
            ),
            "LSX_MoveRelSingleAxis",
        )

    def get_pos_single_axis(self, lsid: int, axis: int) -> float:
        value = c_double()
        self._check(
            self._dll.LSX_GetPosSingleAxis(
                c_int(lsid),
                c_int(axis),
                byref(value),
            ),
            "LSX_GetPosSingleAxis",
        )
        return float(value.value)

    def stop_axes(self, lsid: int) -> int:
        return self._check(self._dll.LSX_StopAxes(c_int(lsid)), "LSX_StopAxes")

    def get_status(self, lsid: int) -> str:
        buffer = create_string_buffer(64)
        self._check(
            self._dll.LSX_GetStatus(c_int(lsid), buffer, c_int(len(buffer))),
            "LSX_GetStatus",
        )
        return buffer.value.decode("ascii", errors="ignore")

    def get_status_axis(self, lsid: int) -> str:
        buffer = create_string_buffer(64)
        self._check(
            self._dll.LSX_GetStatusAxis(c_int(lsid), buffer, c_int(len(buffer))),
            "LSX_GetStatusAxis",
        )
        return buffer.value.decode("ascii", errors="ignore")

    def get_error(self, lsid: int) -> int:
        error = c_int()
        self._check(self._dll.LSX_GetError(c_int(lsid), byref(error)), "LSX_GetError")
        return int(error.value)

    def get_dll_version_string(self, lsid: int = 0) -> str:
        buffer = create_string_buffer(128)
        self._check(
            self._dll.LSX_GetDLLVersionString(c_int(lsid), buffer, c_int(len(buffer))),
            "LSX_GetDLLVersionString",
        )
        return buffer.value.decode("ascii", errors="ignore")

    def set_limit(self, lsid: int, axis: int, lower: float, upper: float) -> int:
        return self._check(
            self._dll.LSX_SetLimit(c_int(lsid), c_int(axis), c_double(lower), c_double(upper)),
            "LSX_SetLimit",
        )

    def set_limit_control(self, lsid: int, axis: int, active: bool) -> int:
        return self._check(
            self._dll.LSX_SetLimitControl(c_int(lsid), c_int(axis), c_bool(active)),
            "LSX_SetLimitControl",
        )

    def wait_for_axis_stop(self, lsid: int, flags: int, timeout_ms: int) -> bool:
        timed_out = c_bool(False)
        self._check(
            self._dll.LSX_WaitForAxisStop(
                c_int(lsid),
                c_int(flags),
                c_int(timeout_ms),
                byref(timed_out),
            ),
            "LSX_WaitForAxisStop",
        )
        return bool(timed_out.value)

    @staticmethod
    def _check(result: int, function_name: str = "TANGO DLL call") -> int:
        if result != 0:
            raise TangoDllError.from_code(result, function_name)
        return result


class VendorStageController(StageController):
    """Real stage adapter for Marzhauser TANGO controllers."""

    def __init__(
        self,
        connection_params: dict[str, Any] | None = None,
        *,
        binding: TangoDllBinding | Any | None = None,
    ) -> None:
        self._connection_params = connection_params or {}
        self._binding = binding
        self._connected = False
        self._lsid: int | None = None
        self._axis = int(self._connection_params.get("axis", 3))
        self._move_timeout_ms = int(self._connection_params.get("move_timeout_ms", 10000))
        self._software_limits = (
            float(self._connection_params.get("lower_limit", -10.0)),
            float(self._connection_params.get("upper_limit", 10.0)),
        )

    async def connect(self) -> None:
        if self._connected:
            return
        self._validate_connection_params()
        binding = self._get_binding()
        lsid = binding.create_lsid()
        binding.connect_simple(
            lsid=lsid,
            interface_type=int(self._connection_params.get("interface_type", 1)),
            com_name=self._connection_params.get("com_name"),
            baud_rate=int(self._connection_params.get("baud_rate", 57600)),
            show_protocol=bool(self._connection_params.get("show_protocol", False)),
        )
        self._lsid = lsid
        self._connected = True

    async def disconnect(self) -> None:
        if not self._connected or self._lsid is None:
            return
        binding = self._get_binding()
        binding.disconnect(self._lsid)
        binding.free_lsid(self._lsid)
        self._lsid = None
        self._connected = False

    async def home(self) -> None:
        raise NotImplementedError(
            "TANGO homing/calibration flow depends on stage limit-switch configuration. "
            "Map Calibrate/CalibrateEx after confirming hardware wiring."
        )

    async def get_position(self) -> float:
        self._ensure_connected()
        return float(self._get_binding().get_pos_single_axis(self._lsid, self._axis))

    async def move_absolute(self, z: float) -> None:
        self._ensure_connected()
        self._ensure_within_limits(z)
        binding = self._get_binding()
        binding.move_abs_single_axis(self._lsid, self._axis, z, False)
        await self._wait_until_stopped()

    async def move_relative(self, dz: float) -> None:
        self._ensure_connected()
        current = await self.get_position()
        self._ensure_within_limits(current + dz)
        binding = self._get_binding()
        binding.move_rel_single_axis(self._lsid, self._axis, dz, False)
        await self._wait_until_stopped()

    async def stop(self) -> None:
        self._ensure_connected()
        self._get_binding().stop_axes(self._lsid)

    async def is_busy(self) -> bool:
        self._ensure_connected()
        axis_status = self._get_binding().get_status_axis(self._lsid)
        return "M" in axis_status

    async def set_limits(self, lower: float, upper: float) -> None:
        self._ensure_connected()
        if lower >= upper:
            raise ValueError("Lower limit must be smaller than upper limit.")
        self._software_limits = (lower, upper)
        binding = self._get_binding()
        binding.set_limit(self._lsid, self._axis, lower, upper)
        binding.set_limit_control(self._lsid, self._axis, True)

    async def get_status(self) -> dict[str, Any]:
        if not self._connected or self._lsid is None:
            return {
                "connected": False,
                "mode": "tango",
                "axis": self._axis,
                "position": None,
                "limits": {
                    "lower": self._software_limits[0],
                    "upper": self._software_limits[1],
                },
            }

        binding = self._get_binding()
        return {
            "connected": True,
            "mode": "tango",
            "axis": self._axis,
            "position": binding.get_pos_single_axis(self._lsid, self._axis),
            "busy": "M" in binding.get_status_axis(self._lsid),
            "controller_status": binding.get_status(self._lsid),
            "error_code": binding.get_error(self._lsid),
            "limits": {
                "lower": self._software_limits[0],
                "upper": self._software_limits[1],
            },
        }

    def _get_binding(self) -> TangoDllBinding | Any:
        if self._binding is None:
            dll_path = self._connection_params.get("dll_path")
            if not dll_path:
                raise RuntimeError(
                    "Missing stage DLL path. Set devices.stage.connection_params.dll_path."
                )
            resolved_path = Path(str(dll_path))
            if not resolved_path.exists():
                raise RuntimeError(f"Configured stage DLL path does not exist: {resolved_path}")
            self._binding = TangoDllBinding(dll_path)
        return self._binding

    def _validate_connection_params(self) -> None:
        interface_type = int(self._connection_params.get("interface_type", 1))
        axis = int(self._connection_params.get("axis", 3))
        if axis < 1 or axis > 4:
            raise RuntimeError(f"Configured stage axis must be between 1 and 4, got {axis}.")
        if interface_type == 1 and not self._connection_params.get("com_name"):
            raise RuntimeError(
                "Configured TANGO stage interface_type=1 requires connection_params.com_name."
            )

    def _ensure_connected(self) -> None:
        if not self._connected or self._lsid is None:
            raise RuntimeError("Stage is not connected.")

    def _ensure_within_limits(self, z: float) -> None:
        lower, upper = self._software_limits
        if not lower <= z <= upper:
            raise ValueError(f"Requested position {z} is outside limits [{lower}, {upper}].")

    async def _wait_until_stopped(self) -> None:
        binding = self._get_binding()
        timed_out = await asyncio.to_thread(
            binding.wait_for_axis_stop,
            self._lsid,
            1 << (self._axis - 1),
            self._move_timeout_ms,
        )
        if timed_out:
            raise TangoDllError(
                f"TANGO axis {self._axis} did not stop within {self._move_timeout_ms} ms."
            )
