from __future__ import annotations

import pytest

from raman_autofocus.devices.hardware.stage_template import VendorStageController


class FakeTangoBinding:
    def __init__(self) -> None:
        self.connected = False
        self.lsid = 7
        self.axis_positions = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
        self.limit_calls: list[tuple[int, float, float]] = []
        self.limit_control_calls: list[tuple[int, bool]] = []
        self.stop_called = False

    def create_lsid(self) -> int:
        return self.lsid

    def connect_simple(
        self,
        lsid: int,
        interface_type: int,
        com_name: str | None,
        baud_rate: int,
        show_protocol: bool,
    ) -> int:
        self.connected = True
        self.connect_args = (lsid, interface_type, com_name, baud_rate, show_protocol)
        return 0

    def disconnect(self, lsid: int) -> int:
        self.connected = False
        self.disconnect_args = (lsid,)
        return 0

    def free_lsid(self, lsid: int) -> int:
        self.free_lsid_args = (lsid,)
        return 0

    def move_abs_single_axis(self, lsid: int, axis: int, value: float, wait: bool) -> int:
        self.axis_positions[axis] = value
        self.move_abs_args = (lsid, axis, value, wait)
        return 0

    def move_rel_single_axis(self, lsid: int, axis: int, value: float, wait: bool) -> int:
        self.axis_positions[axis] += value
        self.move_rel_args = (lsid, axis, value, wait)
        return 0

    def get_pos_single_axis(self, lsid: int, axis: int) -> float:
        self.get_pos_args = (lsid, axis)
        return self.axis_positions[axis]

    def stop_axes(self, lsid: int) -> int:
        self.stop_called = True
        return 0

    def get_status(self, lsid: int) -> str:
        return "@"

    def get_status_axis(self, lsid: int) -> str:
        return "@  @  @  @"

    def get_error(self, lsid: int) -> int:
        return 0

    def set_limit(self, lsid: int, axis: int, lower: float, upper: float) -> int:
        self.limit_calls.append((axis, lower, upper))
        return 0

    def set_limit_control(self, lsid: int, axis: int, active: bool) -> int:
        self.limit_control_calls.append((axis, active))
        return 0

    def wait_for_axis_stop(self, lsid: int, flags: int, timeout_ms: int) -> bool:
        self.wait_args = (lsid, flags, timeout_ms)
        return False


@pytest.mark.asyncio
async def test_vendor_stage_controller_maps_core_stage_calls_to_tango_binding() -> None:
    binding = FakeTangoBinding()
    controller = VendorStageController(
        connection_params={
            "com_name": "COM5",
            "baud_rate": 57600,
            "axis": 3,
            "show_protocol": False,
            "move_timeout_ms": 1500,
        },
        binding=binding,
    )

    await controller.connect()
    await controller.set_limits(-2.0, 4.0)
    await controller.move_absolute(1.25)
    await controller.move_relative(0.5)
    position = await controller.get_position()
    busy = await controller.is_busy()
    status = await controller.get_status()
    await controller.stop()
    await controller.disconnect()

    assert binding.connect_args == (7, 1, "COM5", 57600, False)
    assert binding.limit_calls == [(3, -2.0, 4.0)]
    assert binding.limit_control_calls == [(3, True)]
    assert binding.move_abs_args == (7, 3, 1.25, False)
    assert binding.move_rel_args == (7, 3, 0.5, False)
    assert position == pytest.approx(1.75)
    assert busy is False
    assert status["axis"] == 3
    assert status["position"] == pytest.approx(1.75)
    assert binding.stop_called is True
    assert binding.free_lsid_args == (7,)
