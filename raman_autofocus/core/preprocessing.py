"""Configurable preprocessing pipeline for Raman spectra."""

from __future__ import annotations

import numpy as np
from scipy.signal import savgol_filter

from raman_autofocus.schemas.config import PreprocessingSettings


class PreprocessingPipeline:
    """Applies configurable cleanup and normalization steps."""

    def __init__(self, settings: PreprocessingSettings) -> None:
        self.settings = settings

    def apply(
        self, axis: np.ndarray, spectrum: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Process an axis/spectrum pair and return the transformed arrays."""
        processed_axis = np.asarray(axis, dtype=float).copy()
        processed_spectrum = np.asarray(spectrum, dtype=float).copy()

        processed_spectrum = np.nan_to_num(
            processed_spectrum, nan=0.0, posinf=0.0, neginf=0.0
        )

        if self.settings.crop_min is not None or self.settings.crop_max is not None:
            lower = self.settings.crop_min if self.settings.crop_min is not None else float(processed_axis.min())
            upper = self.settings.crop_max if self.settings.crop_max is not None else float(processed_axis.max())
            mask = (processed_axis >= lower) & (processed_axis <= upper)
            processed_axis = processed_axis[mask]
            processed_spectrum = processed_spectrum[mask]

        if (
            self.settings.savgol_window_length is not None
            and self.settings.savgol_polyorder is not None
            and processed_spectrum.size >= self.settings.savgol_window_length
        ):
            window = self.settings.savgol_window_length
            if window % 2 == 0:
                window += 1
            if window <= processed_spectrum.size and window > self.settings.savgol_polyorder:
                processed_spectrum = savgol_filter(
                    processed_spectrum,
                    window_length=window,
                    polyorder=self.settings.savgol_polyorder,
                    mode="interp",
                )

        if self.settings.baseline_correction:
            processed_spectrum = processed_spectrum - float(np.min(processed_spectrum))

        if self.settings.normalize:
            max_value = float(np.max(processed_spectrum))
            if max_value > 0:
                processed_spectrum = processed_spectrum / max_value

        return processed_axis, processed_spectrum
