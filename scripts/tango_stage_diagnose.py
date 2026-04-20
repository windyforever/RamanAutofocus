"""Minimal preflight diagnostics for the bundled TANGO stage DLL."""

from __future__ import annotations

import json
from pathlib import Path

from raman_autofocus.core.config_loader import load_app_config
from raman_autofocus.devices.hardware.tango_diagnostics import (
    build_tango_diagnostic_report,
    resolve_default_tango_dll_path,
)


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    config = load_app_config(repo_root / "config" / "defaults.yaml")
    connection_params = config.devices.stage.connection_params.model_dump(mode="python")

    if not connection_params.get("dll_path"):
        connection_params["dll_path"] = str(resolve_default_tango_dll_path(repo_root))

    report = build_tango_diagnostic_report(
        repo_root=repo_root,
        connection_params=connection_params,
        probe_connection=bool(connection_params.get("com_name")),
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
