"""Filesystem-backed storage for autofocus runs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from raman_autofocus.schemas.autofocus import (
    AutofocusResult,
    AutofocusRunConfig,
    ScanPointRecord,
)


class FileSystemRunStorage:
    """Persist autofocus artifacts under one run directory."""

    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir)

    def create_run_dir(self, run_id: str) -> Path:
        """Create and return the run directory."""
        run_dir = self.base_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "spectra").mkdir(exist_ok=True)
        return run_dir

    def save_config_snapshot(
        self,
        run_dir: Path,
        config: AutofocusRunConfig,
    ) -> None:
        """Write the configuration snapshot for a run."""
        snapshot_path = run_dir / "config_snapshot.json"
        snapshot_path.write_text(
            json.dumps(config.model_dump(mode="json"), indent=2),
            encoding="utf-8",
        )

    def save_spectrum(
        self,
        run_dir: Path,
        point_index: int,
        axis: np.ndarray,
        spectrum: np.ndarray,
        suffix: str = "raw",
    ) -> str:
        """Save spectrum arrays as NPY artifacts."""
        spectra_dir = run_dir / "spectra"
        prefix = spectra_dir / f"point_{point_index:04d}_{suffix}"
        np.save(prefix.with_name(f"{prefix.name}_axis.npy"), axis)
        np.save(prefix.with_name(f"{prefix.name}_spectrum.npy"), spectrum)
        return str(prefix.with_name(f"{prefix.name}_spectrum.npy"))

    def save_scan_tables(self, run_dir: Path, scan_points: list[ScanPointRecord]) -> None:
        """Write scan points as CSV tables for downstream plotting."""
        rows = [
            {
                "index": point.index,
                "stage": point.stage,
                "z": point.z,
                "metric_value": point.metric_value,
                "attempts": point.attempts,
                "raw_spectrum_path": point.raw_spectrum_path,
                "processed_spectrum_path": point.processed_spectrum_path,
                "error": point.error,
            }
            for point in scan_points
        ]
        for filename in ("scan_points.csv", "metrics_plot_data.csv"):
            with (run_dir / filename).open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()) if rows else ["index", "stage", "z", "metric_value", "attempts", "raw_spectrum_path", "processed_spectrum_path", "error"])
                writer.writeheader()
                if rows:
                    writer.writerows(rows)

    def save_result(self, run_dir: Path, result: AutofocusResult) -> None:
        """Write final run result JSON."""
        (run_dir / "result.json").write_text(
            json.dumps(result.model_dump(mode="json"), indent=2),
            encoding="utf-8",
        )
