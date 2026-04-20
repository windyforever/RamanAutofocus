from __future__ import annotations

import pytest

from raman_autofocus.devices.mocks.stage import MockStageController


@pytest.mark.asyncio
async def test_mock_stage_moves_and_reports_position() -> None:
    stage = MockStageController()
    await stage.connect()
    await stage.move_absolute(1.25)

    assert await stage.get_position() == pytest.approx(1.25)
    assert await stage.is_busy() is False


@pytest.mark.asyncio
async def test_mock_stage_rejects_out_of_bounds_move() -> None:
    stage = MockStageController(lower_limit=-1.0, upper_limit=1.0)
    await stage.connect()

    with pytest.raises(ValueError):
        await stage.move_absolute(2.0)
