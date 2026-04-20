from __future__ import annotations

import pytest

from raman_autofocus.devices.hardware.stage_template import VendorStageController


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
