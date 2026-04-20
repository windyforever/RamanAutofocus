from __future__ import annotations

import numpy as np

from raman_autofocus.core.preprocessing import PreprocessingPipeline
from raman_autofocus.schemas.config import PreprocessingSettings


def test_preprocessing_pipeline_cleans_crops_and_normalizes() -> None:
    axis = np.array([100.0, 200.0, 300.0, 400.0, 500.0])
    spectrum = np.array([np.nan, 2.0, 4.0, np.inf, 8.0])
    settings = PreprocessingSettings(
        enabled=True,
        crop_min=150.0,
        crop_max=450.0,
        normalize=True,
        baseline_correction=True,
    )

    processed_axis, processed_spectrum = PreprocessingPipeline(settings).apply(axis, spectrum)

    assert processed_axis.tolist() == [200.0, 300.0, 400.0]
    assert processed_spectrum.min() >= 0.0
    assert processed_spectrum.max() == 1.0


def test_preprocessing_pipeline_applies_savgol_when_configured() -> None:
    axis = np.linspace(100.0, 1000.0, 7)
    spectrum = np.array([0.0, 1.0, 4.0, 8.0, 4.0, 1.0, 0.0])
    settings = PreprocessingSettings(
        enabled=True,
        savgol_window_length=5,
        savgol_polyorder=2,
    )

    _, processed_spectrum = PreprocessingPipeline(settings).apply(axis, spectrum)

    assert processed_spectrum.shape == spectrum.shape
    assert not np.allclose(processed_spectrum, spectrum)
