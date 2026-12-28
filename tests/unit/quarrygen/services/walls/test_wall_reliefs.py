from collections.abc import Callable
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import LUMP_OCTAVES, SAWN_OFFSETS
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import BlastedWall, SawnWall, WeatheredWall
from quarrygen.services.walls.blasted_relief import BeddedBlocks, RockFacets, blasted_relief
from quarrygen.services.walls.sawn_relief import SawnRelief
from quarrygen.services.walls.styled_relief import StyledRelief, SwollenRelief
from quarrygen.services.walls.wall_relief import WallRelief
from quarrygen.services.walls.weathered_relief import WeatheredRelief
from tests.constants.walls import (
    RELIEF_HEIGHT_COUNT,
    RELIEF_LOOP,
    RELIEF_MAX_HEIGHT,
    RELIEF_SEEDS,
    RELIEF_STATION_COUNT,
    RELIEF_TOLERANCE,
)

DEPTH = 1.0
BLASTED = BlastedWall(1.5, 1.9, 4.5)
SAWN = SawnWall(3.0, 6.0)
WEATHERED = WeatheredWall(4.0)
RELIEFS: dict[str, Callable[[int], WallRelief]] = {
    "facets": lambda seed: RockFacets(seed, 4.5, DEPTH, RELIEF_LOOP),
    "blocks": lambda seed: BeddedBlocks(seed, BLASTED, DEPTH, RELIEF_LOOP),
    "blasted": lambda seed: blasted_relief(seed, BLASTED, DEPTH, RELIEF_LOOP),
    "sawn": lambda seed: SawnRelief(seed, SAWN, DEPTH, 0.25, RELIEF_LOOP),
    "weathered": lambda seed: WeatheredRelief(seed, WEATHERED, DEPTH, RELIEF_LOOP),
}


def places() -> tuple[FloatArray, FloatArray]:
    stations, heights = np.meshgrid(
        np.linspace(0.1, RELIEF_LOOP - 0.1, RELIEF_STATION_COUNT),
        np.linspace(-1.0, RELIEF_MAX_HEIGHT, RELIEF_HEIGHT_COUNT),
    )
    return stations, heights


@pytest.mark.parametrize("name", RELIEFS)
@pytest.mark.parametrize("seed", range(RELIEF_SEEDS))
def test_evaluate_is_finite_repeatable_and_meets_itself_round_the_loop(seed: int, name: str) -> None:
    stations, heights = places()

    depths = RELIEFS[name](seed).evaluate(stations, heights)

    assert bool(np.all(np.isfinite(depths))) is True
    np.testing.assert_array_equal(depths, RELIEFS[name](seed).evaluate(stations, heights))
    np.testing.assert_allclose(
        depths, RELIEFS[name](seed).evaluate(stations + RELIEF_LOOP, heights), atol=RELIEF_TOLERANCE
    )


@pytest.mark.parametrize("name", RELIEFS)
def test_evaluate_differs_between_seeds(name: str) -> None:
    first, second = (RELIEFS[name](seed).evaluate(*places()) for seed in (1, 2))

    assert bool(np.mean(np.abs(first - second) > RELIEF_TOLERANCE) > 0.5) is True


@pytest.mark.parametrize("name", RELIEFS)
def test_evaluate_does_not_repeat_along_the_wall(name: str) -> None:
    depths = RELIEFS[name](1).evaluate(*places())
    centred = depths - np.mean(depths)
    alike = [
        float(np.sum(centred * np.roll(centred, shift, axis=1)) / np.sum(centred * centred))
        for shift in range(RELIEF_STATION_COUNT // 5, 4 * RELIEF_STATION_COUNT // 5)
    ]

    assert bool(max(alike) < 0.6) is True


def test_sawn_steps_stand_upright_at_one_of_the_offsets() -> None:
    lean = 0.25
    stations, heights = places()

    depths = SawnRelief(3, SAWN, DEPTH, lean, RELIEF_LOOP).evaluate(stations, heights)

    steps = np.floor(heights / SAWN.step_height)
    offsets = depths - lean * (heights - (steps + 0.5) * SAWN.step_height)
    nearest = np.min(np.abs(offsets[..., np.newaxis] - DEPTH * np.array(SAWN_OFFSETS)), axis=-1)
    np.testing.assert_allclose(0.0, nearest, atol=RELIEF_TOLERANCE)


def test_weathered_stays_within_the_sum_of_its_lumps() -> None:
    depths = WeatheredRelief(3, WEATHERED, DEPTH, RELIEF_LOOP).evaluate(*places())

    assert bool(np.max(np.abs(depths)) <= DEPTH * sum(share for share, _ in LUMP_OCTAVES)) is True


def constant(mocker: pytest_mock.MockerFixture, value: float) -> Any:
    relief = mocker.MagicMock()
    relief.evaluate.side_effect = lambda stations, _: np.full(stations.shape, value)
    return relief


def test_styled_mixes_the_base_and_the_accents_by_their_weights(mocker: pytest_mock.MockerFixture) -> None:
    styles = mocker.MagicMock()
    styles.weights.return_value = np.array([[0.0, 0.0], [0.25, 0.0], [0.0, 1.0]])
    relief = StyledRelief(styles, constant(mocker, 1.0), (constant(mocker, 5.0), constant(mocker, 9.0)))

    np.testing.assert_allclose([1.0, 2.0, 9.0], relief.evaluate(np.arange(3.0), np.zeros(3)))


def test_styled_skips_an_accent_without_weight(mocker: pytest_mock.MockerFixture) -> None:
    styles = mocker.MagicMock()
    styles.weights.return_value = np.zeros((3, 1))
    accent = constant(mocker, 5.0)

    StyledRelief(styles, constant(mocker, 1.0), (accent,)).evaluate(np.arange(3.0), np.zeros(3))

    accent.evaluate.assert_not_called()


def test_swollen_adds_the_swell(mocker: pytest_mock.MockerFixture) -> None:
    relief = SwollenRelief(constant(mocker, 0.5), constant(mocker, 2.0))

    np.testing.assert_allclose(2.5, relief.evaluate(np.arange(3.0), np.zeros(3)))
