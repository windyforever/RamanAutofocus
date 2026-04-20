from __future__ import annotations

import numpy as np
import pytest

from raman_autofocus.devices.mocks.raman import MockRamanAcquisitionDevice


@pytest.mark.asyncio
async def test_mock_raman_generates_axis_and_spectrum() -> None:
    device = MockRamanAcquisitionDevice()
    await device.connect()
    axis, spectrum = await device.acquire_spectrum(z_position=0.0)

    assert axis.shape == spectrum.shape
    assert axis.ndim == 1
    assert float(np.max(spectrum)) > 0.0


@pytest.mark.asyncio
async def test_mock_raman_signal_is_stronger_near_true_focus() -> None:
    device = MockRamanAcquisitionDevice(z_focus_true=5.0, noise_sigma=0.0)
    await device.connect()
    _, focused = await device.acquire_spectrum(z_position=5.0)
    _, defocused = await device.acquire_spectrum(z_position=1.0)

    assert float(np.sum(focused)) > float(np.sum(defocused))
