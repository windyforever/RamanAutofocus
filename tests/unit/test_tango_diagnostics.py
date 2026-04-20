from __future__ import annotations

from pathlib import Path

from raman_autofocus.devices.hardware.tango_diagnostics import (
    build_tango_diagnostic_report,
    resolve_default_tango_dll_path,
)


class FakeBinding:
    def __init__(self, dll_path: str | Path) -> None:
        self.dll_path = str(dll_path)

    def get_dll_version_string(self, lsid: int = 0) -> str:
        return "TANGO DLL 1.39.6"


def test_resolve_default_tango_dll_path_prefers_local_64bit_bundle() -> None:
    path = resolve_default_tango_dll_path(Path("C:/XJTU/自动对焦"))

    assert "TangoDLL_64bit_V1396" in str(path)
    assert path.name == "Tango_DLL.dll"


def test_build_tango_diagnostic_report_reports_success_for_loadable_binding(tmp_path: Path) -> None:
    fake_dll = tmp_path / "Tango_DLL.dll"
    fake_dll.write_text("placeholder", encoding="utf-8")

    report = build_tango_diagnostic_report(
        repo_root=tmp_path,
        connection_params={
            "dll_path": str(fake_dll),
            "interface_type": 1,
            "com_name": "COM5",
            "axis": 3,
        },
        binding_factory=FakeBinding,
    )

    assert report["ok"] is True
    assert report["dll_version"] == "TANGO DLL 1.39.6"
    assert report["axis"] == 3
    assert report["com_name"] == "COM5"


def test_build_tango_diagnostic_report_flags_missing_dll() -> None:
    report = build_tango_diagnostic_report(
        repo_root=Path("C:/XJTU/自动对焦"),
        connection_params={
            "dll_path": "C:/missing/Tango_DLL.dll",
            "interface_type": 1,
            "com_name": "COM5",
            "axis": 3,
        },
    )

    assert report["ok"] is False
    assert "does not exist" in str(report["error"])
