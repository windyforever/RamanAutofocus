from __future__ import annotations

from raman_autofocus.devices.hardware.stage_template import VendorStageController
from raman_autofocus.services.device_manager import DeviceManager
from raman_autofocus.schemas.config import AppConfig


def test_device_manager_passes_stage_connection_params_to_vendor_adapter() -> None:
    config = AppConfig.model_validate(
        {
            "devices": {
                "stage": {
                    "mock": False,
                    "connection_params": {
                        "dll_path": "C:/Vendor/Tango_DLL.dll",
                        "com_name": "COM7",
                        "axis": 3,
                    },
                }
            }
        }
    )

    manager = DeviceManager.from_config(config)

    assert isinstance(manager.stage, VendorStageController)
    assert manager.stage._connection_params["com_name"] == "COM7"
    assert manager.stage._connection_params["dll_path"] == "C:/Vendor/Tango_DLL.dll"
    assert manager.stage._connection_params["axis"] == 3
