import numpy as np
import pytest

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.mask_distance import MaskDistance, SmoothMaskDistance, grid_steps
from tests.constants.features import (
    MASK_DISTANCE_GRID_STEPS,
    MASK_DISTANCE_HUGE_REACH,
    MASK_DISTANCE_REACH,
    MASK_DISTANCE_SEED,
    MASK_DISTANCE_SHAPE,
)
from tests.constants.terrain import COARSE_HEIGHT_SPACING


def seeded_mask() -> BoolArray:
    mask = np.zeros(MASK_DISTANCE_SHAPE, dtype=np.bool_)
    mask[MASK_DISTANCE_SEED] = True
    return mask


def chebyshev_steps() -> FloatArray:
    rows, columns = np.indices(MASK_DISTANCE_SHAPE)
    return np.maximum(np.abs(rows - MASK_DISTANCE_SEED[0]), np.abs(columns - MASK_DISTANCE_SEED[1])).astype(np.float64)


@pytest.mark.parametrize("spacing", [1.0, COARSE_HEIGHT_SPACING])
def test_evaluate_gives_the_chebyshev_distance_within_reach_and_infinity_beyond(spacing: float) -> None:
    steps = chebyshev_steps()
    expected = np.where(steps * spacing <= MASK_DISTANCE_REACH * spacing, steps * spacing, np.inf)

    result = MaskDistance(spacing).evaluate(seeded_mask(), MASK_DISTANCE_REACH * spacing)

    np.testing.assert_array_equal(expected, result)


def test_evaluate_is_zero_on_the_mask() -> None:
    result = MaskDistance().evaluate(seeded_mask(), MASK_DISTANCE_REACH)

    assert 0.0 == result[MASK_DISTANCE_SEED]


def test_evaluate_of_an_empty_mask_is_infinite_everywhere() -> None:
    result = MaskDistance().evaluate(np.zeros(MASK_DISTANCE_SHAPE, dtype=np.bool_), MASK_DISTANCE_REACH)

    assert bool(np.all(np.isinf(result))) is True


def test_evaluate_takes_the_nearest_of_several_cells() -> None:
    mask = seeded_mask()
    mask[0, 0] = True

    result = MaskDistance().evaluate(mask, float(max(MASK_DISTANCE_SHAPE)))

    np.testing.assert_array_equal(
        np.minimum(chebyshev_steps(), np.maximum(*np.indices(MASK_DISTANCE_SHAPE)).astype(np.float64)), result
    )


def test_evaluate_leaves_the_mask_unchanged() -> None:
    mask = seeded_mask()

    MaskDistance().evaluate(mask, MASK_DISTANCE_REACH)

    np.testing.assert_array_equal(seeded_mask(), mask)


def straight_steps() -> FloatArray:
    rows, columns = np.indices(MASK_DISTANCE_SHAPE)
    return np.asarray(np.hypot(rows - MASK_DISTANCE_SEED[0], columns - MASK_DISTANCE_SEED[1]), dtype=np.float64)


@pytest.mark.parametrize("spacing", [0.5, 1.0, COARSE_HEIGHT_SPACING])
def test_smooth_evaluate_gives_the_straight_distance_everywhere_within_reach(spacing: float) -> None:
    within = straight_steps() <= MASK_DISTANCE_REACH

    result = SmoothMaskDistance(spacing).evaluate(seeded_mask(), MASK_DISTANCE_REACH * spacing)

    np.testing.assert_allclose((straight_steps() * spacing)[within], result[within])
    assert bool(np.all(result[~within] > MASK_DISTANCE_REACH * spacing)) is True


def test_smooth_evaluate_of_an_empty_mask_is_infinite_everywhere() -> None:
    result = SmoothMaskDistance().evaluate(np.zeros(MASK_DISTANCE_SHAPE, dtype=np.bool_), MASK_DISTANCE_REACH)

    assert bool(np.all(np.isinf(result))) is True


@pytest.mark.parametrize("seed", range(20))
def test_smooth_evaluate_is_the_distance_to_the_nearest_of_random_cells(seed: int) -> None:
    mask = np.random.default_rng(seed).random(MASK_DISTANCE_SHAPE) < 0.1
    mask[MASK_DISTANCE_SEED] = True
    cells, places = np.argwhere(mask), np.moveaxis(np.indices(MASK_DISTANCE_SHAPE), 0, -1)
    nearest = np.min(np.linalg.norm(places[:, :, np.newaxis] - cells, axis=-1), axis=-1)

    result = SmoothMaskDistance().evaluate(mask, float(sum(MASK_DISTANCE_SHAPE)))

    np.testing.assert_allclose(nearest, result)


@pytest.mark.parametrize(("reach", "spacing", "steps"), MASK_DISTANCE_GRID_STEPS)
def test_grid_steps_cover_the_reach_but_never_more_than_the_grid(reach: float, spacing: float, steps: int) -> None:
    assert steps == grid_steps(reach, spacing, MASK_DISTANCE_SHAPE)


@pytest.mark.parametrize("seed_cell", [(0, 0), MASK_DISTANCE_SEED, (6, 8)])
@pytest.mark.parametrize("subject", [MaskDistance(0.5), SmoothMaskDistance(0.5)])
def test_a_huge_reach_gives_the_distances_of_a_reach_of_the_whole_map(
    subject: MaskDistance | SmoothMaskDistance, seed_cell: tuple[int, int]
) -> None:
    mask = np.zeros(MASK_DISTANCE_SHAPE, dtype=np.bool_)
    mask[seed_cell] = True

    result = subject.evaluate(mask, MASK_DISTANCE_HUGE_REACH)

    assert bool(np.all(np.isfinite(result))) is True
    np.testing.assert_array_equal(subject.evaluate(mask, sum(MASK_DISTANCE_SHAPE) * 0.5), result)
