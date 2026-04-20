"""Focus metric strategy implementations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np

from raman_autofocus.schemas.config import MetricSettings


class FocusMetric(Protocol):
    """Strategy interface for Raman focus metrics."""

    def compute(self, spectrum: np.ndarray, axis: np.ndarray | None = None) -> float:
        """Compute the scalar focus score for a spectrum."""


@dataclass(slots=True)
class TotalIntensityMetric:
    """Sum the spectral intensity over the full axis."""

    def compute(self, spectrum: np.ndarray, axis: np.ndarray | None = None) -> float:
        return float(np.sum(spectrum))


@dataclass(slots=True)
class WindowIntegralMetric:
    """Integrate spectral intensity inside one or more axis windows."""

    windows: tuple[tuple[float, float], ...]

    def compute(self, spectrum: np.ndarray, axis: np.ndarray | None = None) -> float:
        if axis is None:
            raise ValueError("WindowIntegralMetric requires a spectral axis.")
        value = 0.0
        for start, end in self.windows:
            mask = (axis >= start) & (axis <= end)
            value += float(np.sum(spectrum[mask]))
        return value


@dataclass(slots=True)
class MaxPeakIntensityMetric:
    """Use the maximum peak height in a selected window or full spectrum."""

    window: tuple[float, float] | None = None

    def compute(self, spectrum: np.ndarray, axis: np.ndarray | None = None) -> float:
        if self.window is None:
            return float(np.max(spectrum))
        if axis is None:
            raise ValueError("MaxPeakIntensityMetric requires a spectral axis when windowed.")
        mask = (axis >= self.window[0]) & (axis <= self.window[1])
        return float(np.max(spectrum[mask]))


@dataclass(slots=True)
class SignalToNoiseMetric:
    """Estimate SNR using peak and noise windows."""

    peak_window: tuple[float, float]
    noise_window: tuple[float, float]

    def compute(self, spectrum: np.ndarray, axis: np.ndarray | None = None) -> float:
        if axis is None:
            raise ValueError("SignalToNoiseMetric requires a spectral axis.")
        peak_mask = (axis >= self.peak_window[0]) & (axis <= self.peak_window[1])
        noise_mask = (axis >= self.noise_window[0]) & (axis <= self.noise_window[1])
        peak = float(np.max(spectrum[peak_mask]))
        noise = float(np.std(spectrum[noise_mask]))
        if noise <= 1e-12:
            return peak
        return peak / noise


@dataclass(slots=True)
class WeightedMetric:
    """Linearly combine multiple focus metrics."""

    components: tuple[tuple[float, FocusMetric], ...]

    def compute(self, spectrum: np.ndarray, axis: np.ndarray | None = None) -> float:
        return float(
            sum(weight * metric.compute(spectrum=spectrum, axis=axis) for weight, metric in self.components)
        )


def build_metric(settings: MetricSettings) -> FocusMetric:
    """Instantiate a focus metric from configuration."""
    name = settings.name.lower()
    params = settings.parameters

    if name == "total_intensity":
        return TotalIntensityMetric()
    if name == "window_integral":
        windows = tuple(tuple(window) for window in params.get("windows", []))
        return WindowIntegralMetric(windows=windows)
    if name == "max_peak_intensity":
        window = params.get("window")
        resolved_window = tuple(window) if window is not None else None
        return MaxPeakIntensityMetric(window=resolved_window)
    if name == "signal_to_noise":
        peak_window = tuple(params["peak_window"])
        noise_window = tuple(params["noise_window"])
        return SignalToNoiseMetric(
            peak_window=peak_window,
            noise_window=noise_window,
        )
    if name == "weighted_sum":
        components = []
        for component in params.get("components", []):
            weight = float(component["weight"])
            child_settings = MetricSettings.model_validate(component["metric"])
            components.append((weight, build_metric(child_settings)))
        return WeightedMetric(components=tuple(components))

    raise ValueError(f"Unsupported metric '{settings.name}'.")
