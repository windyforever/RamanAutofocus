"""Autofocus scanning engine."""

from __future__ import annotations

import asyncio
import time
import uuid
from pathlib import Path
from typing import Awaitable, Callable

import numpy as np

from raman_autofocus.core.metrics import build_metric
from raman_autofocus.core.peak_refinement import refine_peak_position
from raman_autofocus.core.preprocessing import PreprocessingPipeline
from raman_autofocus.devices.interfaces import RamanAcquisitionDevice, StageController
from raman_autofocus.schemas.autofocus import AutofocusResult, AutofocusRunConfig, ScanPointRecord
from raman_autofocus.storage.filesystem import FileSystemRunStorage

ProgressCallback = Callable[[dict[str, object]], Awaitable[None] | None]


class AutofocusEngine:
    """Coordinates stage motion, Raman acquisition, scoring, and persistence."""

    def __init__(
        self,
        *,
        stage: StageController,
        raman: RamanAcquisitionDevice,
        storage: FileSystemRunStorage,
        progress_callback: ProgressCallback | None = None,
    ) -> None:
        self.stage = stage
        self.raman = raman
        self.storage = storage
        self.progress_callback = progress_callback

    async def run(
        self,
        config: AutofocusRunConfig,
        *,
        stop_event: asyncio.Event | None = None,
    ) -> AutofocusResult:
        """Run one autofocus job using the requested scan mode."""
        started_at = time.perf_counter()
        run_id = uuid.uuid4().hex[:12]
        run_dir = self.storage.create_run_dir(run_id)
        self.storage.save_config_snapshot(run_dir, config)

        await self.raman.configure_acquisition(
            integration_time_ms=config.acquisition.integration_time_ms,
            average_count=config.acquisition.average_count,
        )

        metric = build_metric(config.metric)
        preprocessing = PreprocessingPipeline(config.preprocessing)
        scan_points: list[ScanPointRecord] = []
        status = "completed"
        best_z: float | None = None
        best_metric_value: float | None = None
        error_message: str | None = None

        try:
            stage_snapshots = await self._execute_mode(
                config=config,
                run_dir=run_dir,
                metric=metric,
                preprocessing=preprocessing,
                scan_points=scan_points,
                stop_event=stop_event,
            )
            if scan_points and status != "stopped":
                valid_points = [point for point in scan_points if point.metric_value is not None]
                if valid_points:
                    positions = np.array([point.z for point in valid_points], dtype=float)
                    metric_values = np.array([point.metric_value for point in valid_points], dtype=float)
                    best_z, best_metric_value = refine_peak_position(
                        positions=positions,
                        metric_values=metric_values,
                        settings=config.peak_refinement,
                    )
                    await self.stage.move_absolute(best_z)
                else:
                    status = "failed"
                    error_message = "No valid scan points were acquired."
            if stop_event is not None and stop_event.is_set():
                status = "stopped"
        except _AutofocusStopped:
            stage_snapshots = await self._device_snapshot()
            status = "stopped"
        except Exception as exc:
            stage_snapshots = await self._device_snapshot()
            status = "failed"
            error_message = str(exc)

        result = AutofocusResult(
            run_id=run_id,
            status=status,
            best_z=best_z,
            best_metric_value=best_metric_value,
            scan_points=scan_points,
            elapsed_time_s=time.perf_counter() - started_at,
            output_dir=str(run_dir),
            algorithm={
                "mode": config.mode,
                "metric": config.metric.name,
                "peak_refinement": config.peak_refinement.method,
            },
            device_snapshot=stage_snapshots,
            error=error_message,
        )
        self.storage.save_scan_tables(run_dir, scan_points)
        self.storage.save_result(run_dir, result)
        return result

    async def _execute_mode(
        self,
        *,
        config: AutofocusRunConfig,
        run_dir: Path,
        metric,
        preprocessing: PreprocessingPipeline,
        scan_points: list[ScanPointRecord],
        stop_event: asyncio.Event | None,
    ) -> dict[str, object]:
        if config.mode == "coarse_scan":
            positions = _linspace_positions(
                config.scan.z_start,
                config.scan.z_end,
                config.scan.step_size,
            )
            await self._scan_positions(
                positions=positions,
                stage_label="coarse",
                config=config,
                run_dir=run_dir,
                metric=metric,
                preprocessing=preprocessing,
                scan_points=scan_points,
                stop_event=stop_event,
            )
            return await self._device_snapshot()

        positions = _linspace_positions(
            config.scan.z_start,
            config.scan.z_end,
            config.scan.coarse_step_size,
        )
        coarse_points: list[ScanPointRecord] = []
        await self._scan_positions(
            positions=positions,
            stage_label="coarse",
            config=config,
            run_dir=run_dir,
            metric=metric,
            preprocessing=preprocessing,
            scan_points=coarse_points,
            stop_event=stop_event,
        )
        scan_points.extend(coarse_points)
        valid_coarse = [point for point in coarse_points if point.metric_value is not None]
        if not valid_coarse:
            raise RuntimeError("Coarse scan did not produce any valid point.")
        coarse_best = max(valid_coarse, key=lambda point: float(point.metric_value))
        fine_start = max(config.scan.z_start, coarse_best.z - config.scan.coarse_step_size)
        fine_end = min(config.scan.z_end, coarse_best.z + config.scan.coarse_step_size)
        fine_positions = _linspace_positions(
            fine_start,
            fine_end,
            config.scan.fine_step_size,
        )
        await self._scan_positions(
            positions=fine_positions,
            stage_label="fine",
            config=config,
            run_dir=run_dir,
            metric=metric,
            preprocessing=preprocessing,
            scan_points=scan_points,
            stop_event=stop_event,
        )
        return await self._device_snapshot()

    async def _scan_positions(
        self,
        *,
        positions: list[float],
        stage_label: str,
        config: AutofocusRunConfig,
        run_dir: Path,
        metric,
        preprocessing: PreprocessingPipeline,
        scan_points: list[ScanPointRecord],
        stop_event: asyncio.Event | None,
    ) -> None:
        for position in positions:
            if stop_event is not None and stop_event.is_set():
                raise _AutofocusStopped()

            await self.stage.move_absolute(position)
            await asyncio.sleep(config.scan.settle_time_ms / 1000.0)

            point = await self._acquire_point(
                point_index=len(scan_points),
                stage_label=stage_label,
                position=position,
                run_dir=run_dir,
                config=config,
                metric=metric,
                preprocessing=preprocessing,
            )
            scan_points.append(point)

            if self.progress_callback is not None:
                payload = {
                    "event": "autofocus.progress",
                    "stage": stage_label,
                    "z": position,
                    "metric_value": point.metric_value,
                    "completed_points": len(scan_points),
                }
                result = self.progress_callback(payload)
                if asyncio.iscoroutine(result):
                    await result

    async def _acquire_point(
        self,
        *,
        point_index: int,
        stage_label: str,
        position: float,
        run_dir: Path,
        config: AutofocusRunConfig,
        metric,
        preprocessing: PreprocessingPipeline,
    ) -> ScanPointRecord:
        last_error: Exception | None = None

        for attempt in range(1, config.acquisition.retry_count + 2):
            try:
                axis, raw_spectrum = await self.raman.acquire_average(
                    config.acquisition.average_count,
                    z_position=position,
                )
                processed_axis, processed_spectrum = preprocessing.apply(axis, raw_spectrum)
                metric_value = metric.compute(processed_spectrum, processed_axis)
                raw_path = (
                    self.storage.save_spectrum(run_dir, point_index, axis, raw_spectrum, "raw")
                    if config.storage.save_spectra
                    else None
                )
                processed_path = (
                    self.storage.save_spectrum(
                        run_dir, point_index, processed_axis, processed_spectrum, "processed"
                    )
                    if config.storage.save_spectra
                    else None
                )
                return ScanPointRecord(
                    index=point_index,
                    stage=stage_label,
                    z=position,
                    metric_value=metric_value,
                    attempts=attempt,
                    raw_spectrum_path=raw_path,
                    processed_spectrum_path=processed_path,
                )
            except Exception as exc:
                last_error = exc

        if config.acquisition.on_error == "skip":
            return ScanPointRecord(
                index=point_index,
                stage=stage_label,
                z=position,
                attempts=config.acquisition.retry_count + 1,
                error=str(last_error),
            )
        raise RuntimeError(
            f"Failed to acquire spectrum at z={position}: {last_error}"
        ) from last_error

    async def _device_snapshot(self) -> dict[str, object]:
        return {
            "stage": await self.stage.get_status(),
            "raman": await self.raman.get_status(),
        }


class _AutofocusStopped(Exception):
    """Internal sentinel for cooperative stop requests."""


def _linspace_positions(start: float, end: float, step: float) -> list[float]:
    total_steps = int(np.floor((end - start) / step))
    positions = [round(start + index * step, 10) for index in range(total_steps + 1)]
    if not np.isclose(positions[-1], end):
        positions.append(float(end))
    return positions
