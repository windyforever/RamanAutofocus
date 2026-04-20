from __future__ import annotations

import numpy as np
import pytest

from raman_autofocus.core.metrics import (
    MaxPeakIntensityMetric,
    SignalToNoiseMetric,
    TotalIntensityMetric,
    WeightedMetric,
    WindowIntegralMetric,
)


def test_total_intensity_metric_returns_sum() -> None:
    metric = TotalIntensityMetric()
    spectrum = np.array([1.0, 2.0, 3.0, 4.0])

    assert metric.compute(spectrum) == pytest.approx(10.0)


def test_window_integral_metric_sums_selected_regions() -> None:
    axis = np.array([100.0, 200.0, 300.0, 400.0, 500.0])
    spectrum = np.array([1.0, 3.0, 10.0, 4.0, 2.0])
    metric = WindowIntegralMetric(windows=((150.0, 350.0), (450.0, 550.0)))

    assert metric.compute(spectrum, axis) == pytest.approx(15.0)


def test_weighted_metric_combines_sub_metrics() -> None:
    axis = np.array([100.0, 200.0, 300.0, 400.0])
    spectrum = np.array([1.0, 5.0, 2.0, 1.0])
    metric = WeightedMetric(
        components=(
            (0.5, TotalIntensityMetric()),
            (2.0, MaxPeakIntensityMetric(window=(150.0, 350.0))),
        )
    )

    assert metric.compute(spectrum, axis) == pytest.approx(0.5 * 9.0 + 2.0 * 5.0)


def test_signal_to_noise_metric_uses_peak_and_noise_windows() -> None:
    axis = np.array([100.0, 200.0, 300.0, 400.0, 500.0, 600.0])
    spectrum = np.array([1.0, 2.0, 10.0, 2.0, 1.0, 1.0])
    metric = SignalToNoiseMetric(peak_window=(250.0, 350.0), noise_window=(450.0, 650.0))

    assert metric.compute(spectrum, axis) > 5.0
