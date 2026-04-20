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
    probe_connection: bool = False,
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
        if probe_connection:
            report["connection_probe"] = _probe_controller_connection(
                binding=binding,
                connection_params=connection_params,
            )
            report["ok"] = bool(report["connection_probe"]["ok"])
    except Exception as exc:
        report["error"] = str(exc)

    return report


def _probe_controller_connection(
    *,
    binding: Any,
    connection_params: dict[str, Any],
) -> dict[str, Any]:
    """Connect to the controller, read status/position, and disconnect safely."""
    lsid: int | None = None
    try:
        interface_type = int(connection_params.get("interface_type", 1))
        com_name = connection_params.get("com_name")
        baud_rate = int(connection_params.get("baud_rate", 57600))
        show_protocol = bool(connection_params.get("show_protocol", False))
        axis = int(connection_params.get("axis", 3))

        lsid = binding.create_lsid()
        binding.connect_simple(lsid, interface_type, com_name, baud_rate, show_protocol)
        controller_status = binding.get_status(lsid)
        axis_status = binding.get_status_axis(lsid)
        position = binding.get_pos_single_axis(lsid, axis)
        return {
            "ok": True,
            "lsid": lsid,
            "axis": axis,
            "controller_status": controller_status,
            "axis_status": axis_status,
            "position": position,
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc),
            "axis": int(connection_params.get("axis", 3)),
        }
    finally:
        if lsid is not None:
            try:
                binding.disconnect(lsid)
            except Exception:
                pass
            try:
                binding.free_lsid(lsid)
            except Exception:
                pass
