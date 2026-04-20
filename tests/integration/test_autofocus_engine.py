from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from raman_autofocus.core.autofocus import AutofocusEngine
from raman_autofocus.devices.mocks.raman import MockRamanAcquisitionDevice
from raman_autofocus.devices.mocks.stage import MockStageController
from raman_autofocus.schemas.autofocus import AutofocusRunConfig
from raman_autofocus.storage.filesystem import FileSystemRunStorage


@pytest.mark.asyncio
async def test_autofocus_coarse_scan_finds_focus_and_writes_artifacts(
    tmp_path: Path,
) -> None:
    stage = MockStageController(lower_limit=-5.0, upper_limit=5.0)
    raman = MockRamanAcquisitionDevice(z_focus_true=1.4, noise_sigma=0.0)
    storage = FileSystemRunStorage(base_dir=tmp_path)
    engine = AutofocusEngine(stage=stage, raman=raman, storage=storage)
    await stage.connect()
    await raman.connect()

    result = await engine.run(
        AutofocusRunConfig.model_validate(
            {
                "mode": "coarse_scan",
                "scan": {
                    "z_start": -1.0,
                    "z_end": 2.0,
                    "step_size": 0.2,
                    "settle_time_ms": 0,
                },
                "acquisition": {"integration_time_ms": 1, "average_count": 1},
                "metric": {"name": "total_intensity"},
                "storage": {"base_dir": str(tmp_path)},
            }
        )
    )

    assert result.status == "completed"
    assert result.best_z == pytest.approx(1.4, abs=0.21)
    assert Path(result.output_dir, "result.json").exists()
    assert Path(result.output_dir, "scan_points.csv").exists()
    assert Path(result.output_dir, "metrics_plot_data.csv").exists()
    assert any(point.raw_spectrum_path for point in result.scan_points)


@pytest.mark.asyncio
async def test_autofocus_coarse_to_fine_with_parabolic_refinement_improves_focus(
    tmp_path: Path,
) -> None:
    stage = MockStageController(lower_limit=-5.0, upper_limit=5.0)
    raman = MockRamanAcquisitionDevice(z_focus_true=1.37, noise_sigma=0.0)
    storage = FileSystemRunStorage(base_dir=tmp_path)
    engine = AutofocusEngine(stage=stage, raman=raman, storage=storage)
    await stage.connect()
    await raman.connect()

    result = await engine.run(
        AutofocusRunConfig.model_validate(
            {
                "mode": "coarse_to_fine",
                "scan": {
                    "z_start": -1.0,
                    "z_end": 2.0,
                    "coarse_step_size": 0.5,
                    "fine_step_size": 0.1,
                    "settle_time_ms": 0,
                },
                "acquisition": {"integration_time_ms": 1, "average_count": 1},
                "metric": {"name": "total_intensity"},
                "peak_refinement": {"method": "parabolic"},
                "storage": {"base_dir": str(tmp_path)},
            }
        )
    )

    assert result.status == "completed"
    assert result.best_z == pytest.approx(1.37, abs=0.06)
    assert await stage.get_position() == pytest.approx(result.best_z)


class FlakyRamanDevice(MockRamanAcquisitionDevice):
    def __init__(self) -> None:
        super().__init__(z_focus_true=0.5, integration_time_ms=1, noise_sigma=0.0)
        self.failures_remaining = 1

    async def acquire_spectrum(self, z_position: float | None = None):
        if self.failures_remaining > 0:
            self.failures_remaining -= 1
            raise RuntimeError("simulated acquisition failure")
        return await super().acquire_spectrum(z_position=z_position)


@pytest.mark.asyncio
async def test_autofocus_retries_failed_acquisition_and_completes(tmp_path: Path) -> None:
    stage = MockStageController(lower_limit=-5.0, upper_limit=5.0)
    raman = FlakyRamanDevice()
    storage = FileSystemRunStorage(base_dir=tmp_path)
    engine = AutofocusEngine(stage=stage, raman=raman, storage=storage)
    await stage.connect()
    await raman.connect()

    result = await engine.run(
        AutofocusRunConfig.model_validate(
            {
                "mode": "coarse_scan",
                "scan": {
                    "z_start": 0.0,
                    "z_end": 1.0,
                    "step_size": 0.5,
                    "settle_time_ms": 0,
                },
                "acquisition": {
                    "integration_time_ms": 1,
                    "average_count": 1,
                    "retry_count": 1,
                },
                "metric": {"name": "total_intensity"},
                "storage": {"base_dir": str(tmp_path)},
            }
        )
    )

    assert result.status == "completed"
    assert any(point.attempts == 2 for point in result.scan_points)


@pytest.mark.asyncio
async def test_autofocus_honors_stop_event(tmp_path: Path) -> None:
    stage = MockStageController(lower_limit=-5.0, upper_limit=5.0)
    raman = MockRamanAcquisitionDevice(z_focus_true=0.0, integration_time_ms=5, noise_sigma=0.0)
    storage = FileSystemRunStorage(base_dir=tmp_path)
    engine = AutofocusEngine(stage=stage, raman=raman, storage=storage)
    stop_event = asyncio.Event()
    await stage.connect()
    await raman.connect()

    async def trigger_stop() -> None:
        await asyncio.sleep(0.01)
        stop_event.set()

    stopper = asyncio.create_task(trigger_stop())
    result = await engine.run(
        AutofocusRunConfig.model_validate(
            {
                "mode": "coarse_scan",
                "scan": {
                    "z_start": -1.0,
                    "z_end": 1.0,
                    "step_size": 0.1,
                    "settle_time_ms": 0,
                },
                "acquisition": {"integration_time_ms": 5, "average_count": 1},
                "metric": {"name": "total_intensity"},
                "storage": {"base_dir": str(tmp_path)},
            }
        ),
        stop_event=stop_event,
    )
    await stopper

    assert result.status == "stopped"
    assert len(result.scan_points) < 21
