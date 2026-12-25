import numpy as np
import pytest

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.mask_distance import MaskDistance
from tests.constants.features import MASK_DISTANCE_REACH, MASK_DISTANCE_SEED, MASK_DISTANCE_SHAPE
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
