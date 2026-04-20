"""Helpers for preflight diagnostics of the TANGO stage DLL setup."""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any, Callable

from raman_autofocus.devices.hardware.stage_template import TangoDllBinding


def resolve_default_tango_dll_path(repo_root: Path) -> Path:
    """Resolve the bundled TANGO DLL that matches the current Python architecture."""
    bits = struct.calcsize("P") * 8
    folder = "TangoDLL_64bit_V1396" if bits == 64 else "TangoDLL_32bit_V1396"
    return repo_root / "API & DLL" / "DLL Files" / folder / "Tango_DLL.dll"


def build_tango_diagnostic_report(
    *,
    repo_root: Path,
    connection_params: dict[str, Any],
    binding_factory: Callable[[str | Path], Any] = TangoDllBinding,
) -> dict[str, Any]:
    """Produce a non-invasive DLL/config diagnostic report for the TANGO stage."""
    dll_path = Path(
        connection_params.get("dll_path") or resolve_default_tango_dll_path(repo_root)
    )
    report: dict[str, Any] = {
        "ok": False,
        "dll_path": str(dll_path),
        "interface_type": int(connection_params.get("interface_type", 1)),
        "com_name": connection_params.get("com_name"),
        "axis": int(connection_params.get("axis", 3)),
        "python_bits": struct.calcsize("P") * 8,
    }

    if not dll_path.exists():
        report["error"] = f"Configured TANGO DLL path does not exist: {dll_path}"
        return report

    try:
        binding = binding_factory(dll_path)
        report["dll_version"] = binding.get_dll_version_string(0)
        report["ok"] = True
    except Exception as exc:
        report["error"] = str(exc)

    return report
