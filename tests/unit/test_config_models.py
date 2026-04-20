from __future__ import annotations

import pytest

from raman_autofocus.schemas.config import AppConfig


def test_app_config_builds_with_defaults() -> None:
    config = AppConfig()

    assert config.app.name == "Raman Autofocus"
    assert config.devices.stage.mock is True
    assert config.devices.raman.mock is True
    assert config.autofocus.scan.z_start < config.autofocus.scan.z_end


def test_app_config_allows_nested_overrides() -> None:
    config = AppConfig.model_validate(
        {
            "devices": {
                "stage": {
                    "mock": False,
                    "connection_params": {
                        "dll_path": "C:/Vendor/Tango_DLL.dll",
                        "com_name": "COM5",
                        "axis": 3,
                    },
                    "limits": {"lower": -2.0, "upper": 2.0},
                }
            },
            "autofocus": {
                "scan": {
                    "z_start": -1.0,
                    "z_end": 1.0,
                    "step_size": 0.2,
                }
            },
        }
    )

    assert config.devices.stage.mock is False
    assert config.devices.stage.connection_params.dll_path == "C:/Vendor/Tango_DLL.dll"
    assert config.devices.stage.connection_params.axis == 3
    assert config.devices.stage.limits.lower == -2.0
    assert config.autofocus.scan.step_size == 0.2


def test_stage_connection_params_validate_axis_range() -> None:
    with pytest.raises(ValueError):
        AppConfig.model_validate(
            {
                "devices": {
                    "stage": {
                        "mock": False,
                        "connection_params": {
                            "dll_path": "C:/Vendor/Tango_DLL.dll",
                            "axis": 5,
                        },
                    }
                }
            }
        )
