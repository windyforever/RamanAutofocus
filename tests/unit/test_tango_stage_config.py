from __future__ import annotations

from pathlib import Path

import pytest

from raman_autofocus.devices.hardware.stage_template import TangoDllError, VendorStageController


@pytest.mark.asyncio
async def test_vendor_stage_requires_dll_path_when_binding_is_not_injected() -> None:
    controller = VendorStageController(
        connection_params={
            "com_name": "COM5",
            "axis": 3,
        }
    )

    with pytest.raises(RuntimeError, match="DLL path"):
        await controller.connect()


def test_vendor_stage_uses_structured_connection_params_defaults() -> None:
    controller = VendorStageController(
        connection_params={
            "dll_path": "C:/Vendor/Tango_DLL.dll",
        }
    )

    assert controller._axis == 3
    assert controller._move_timeout_ms == 10000


@pytest.mark.asyncio
async def test_vendor_stage_rejects_missing_dll_file_before_loading() -> None:
    controller = VendorStageController(
        connection_params={
            "dll_path": str(Path("C:/missing/Tango_DLL.dll")),
            "com_name": "COM5",
            "axis": 3,
        }
    )

    with pytest.raises(RuntimeError, match="does not exist"):
        await controller.connect()


@pytest.mark.asyncio
async def test_vendor_stage_requires_com_name_for_interface_type_1() -> None:
    controller = VendorStageController(
        connection_params={
            "dll_path": str(Path(__file__)),
            "interface_type": 1,
            "axis": 3,
        }
    )

    with pytest.raises(RuntimeError, match="com_name"):
        await controller.connect()


def test_tango_dll_error_formats_known_error_codes() -> None:
    error = TangoDllError.from_code(4015, "LSX_MoveAbsSingleAxis")

    assert "LSX_MoveAbsSingleAxis" in str(error)
    assert "Limit switch activated in travel direction" in str(error)
