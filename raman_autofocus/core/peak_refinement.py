"""Peak selection and sub-step refinement helpers."""

from __future__ import annotations

import numpy as np
from scipy.signal import savgol_filter

from raman_autofocus.schemas.autofocus import PeakRefinementSettings


def refine_peak_position(
    positions: np.ndarray,
    metric_values: np.ndarray,
    settings: PeakRefinementSettings,
) -> tuple[float, float]:
    """Select the best focus location from sampled scan points."""
    if positions.size == 0:
        raise ValueError("No scan points available for peak refinement.")

    if settings.method == "argmax":
        index = int(np.argmax(metric_values))
        return float(positions[index]), float(metric_values[index])

    if settings.method == "smoothed_argmax":
        if metric_values.size < settings.smoothing_window:
            index = int(np.argmax(metric_values))
            return float(positions[index]), float(metric_values[index])
        window = settings.smoothing_window
        if window % 2 == 0:
            window += 1
        smoothed = savgol_filter(metric_values, window_length=window, polyorder=2, mode="interp")
        index = int(np.argmax(smoothed))
        return float(positions[index]), float(metric_values[index])

    if settings.method == "parabolic":
        index = int(np.argmax(metric_values))
        if index == 0 or index == len(metric_values) - 1:
            return float(positions[index]), float(metric_values[index])
        x1, x2, x3 = positions[index - 1 : index + 2]
        y1, y2, y3 = metric_values[index - 1 : index + 2]
        denominator = (x1 - x2) * (x1 - x3) * (x2 - x3)
        if abs(denominator) < 1e-12:
            return float(positions[index]), float(metric_values[index])
        a = (x3 * (y2 - y1) + x2 * (y1 - y3) + x1 * (y3 - y2)) / denominator
        b = (x3**2 * (y1 - y2) + x2**2 * (y3 - y1) + x1**2 * (y2 - y3)) / denominator
        if abs(a) < 1e-12:
            return float(positions[index]), float(metric_values[index])
        vertex_x = -b / (2.0 * a)
        if not (min(x1, x3) <= vertex_x <= max(x1, x3)):
            return float(positions[index]), float(metric_values[index])
        vertex_y = a * vertex_x**2 + b * vertex_x + (
            y1 - a * x1**2 - b * x1
        )
        return float(vertex_x), float(vertex_y)

    raise ValueError(f"Unsupported peak refinement method '{settings.method}'.")
