import numpy as np
import pytest

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.roads.slope_envelope import SlopeEnvelope
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.roads import (
    ENVELOPE_GRID_SHAPE,
    ENVELOPE_SEEDS,
    ENVELOPE_SLOPES,
    ENVELOPE_SPACINGS,
)


def grid_distances(spacing: float) -> FloatArray:
    rows, columns = np.indices(ENVELOPE_GRID_SHAPE)
    down = np.abs(rows.reshape(-1, 1) - rows.reshape(1, -1))
    across = np.abs(columns.reshape(-1, 1) - columns.reshape(1, -1))
    steps = np.maximum(down, across) + (np.sqrt(2.0) - 1.0) * np.minimum(down, across)
    return np.asarray(spacing * steps, dtype=np.float64)


def expected_limit(
    terrain: FloatArray, shaped: FloatArray, fixed: BoolArray, slope: float, spacing: float
) -> FloatArray:
    rises = slope * grid_distances(spacing)[:, fixed.reshape(-1)]
    highest = np.min(terrain[fixed] + rises, axis=1).reshape(terrain.shape)
    lowest = np.max(terrain[fixed] - rises, axis=1).reshape(terrain.shape)
    filled = np.maximum(terrain, np.minimum(shaped, highest))
    cut = np.minimum(terrain, np.maximum(shaped, lowest))
    return np.asarray(np.where(shaped > terrain, filled, cut), dtype=np.float64)


@pytest.mark.parametrize("spacing", ENVELOPE_SPACINGS)
@pytest.mark.parametrize("slope", ENVELOPE_SLOPES)
@pytest.mark.parametrize("seed", range(ENVELOPE_SEEDS))
def test_limit_keeps_the_change_within_the_slope_from_every_fixed_cell(seed: int, slope: float, spacing: float) -> None:
    source = np.random.default_rng(seed)
    terrain = source.uniform(-20.0, 20.0, ENVELOPE_GRID_SHAPE)
    shaped = source.uniform(-20.0, 20.0, ENVELOPE_GRID_SHAPE)
    fixed = np.zeros(ENVELOPE_GRID_SHAPE, dtype=np.bool_)
    fixed.reshape(-1)[source.integers(0, fixed.size, source.integers(1, 6))] = True

    result = SlopeEnvelope(slope, spacing).limit(terrain, shaped, fixed)

    np.testing.assert_allclose(expected_limit(terrain, shaped, fixed, slope, spacing), result, atol=FLOAT_TOLERANCE)
    np.testing.assert_array_equal(terrain[fixed], result[fixed])


def test_limit_without_fixed_cells_is_the_shaped_ground() -> None:
    shaped = np.random.default_rng(0).uniform(-20.0, 20.0, ENVELOPE_GRID_SHAPE)

    result = SlopeEnvelope(1.0).limit(
        np.zeros(ENVELOPE_GRID_SHAPE), shaped, np.zeros(ENVELOPE_GRID_SHAPE, dtype=np.bool_)
    )

    np.testing.assert_array_equal(shaped, result)


def test_limit_with_every_cell_fixed_is_the_terrain() -> None:
    terrain = np.random.default_rng(1).uniform(-20.0, 20.0, ENVELOPE_GRID_SHAPE)

    result = SlopeEnvelope(1.0).limit(terrain, terrain + 5.0, np.ones(ENVELOPE_GRID_SHAPE, dtype=np.bool_))

    np.testing.assert_array_equal(terrain, result)


@pytest.mark.parametrize("change", [30.0, -30.0])
def test_limit_reaches_as_far_as_the_change_needs(change: float) -> None:
    shape = (1, 41)
    fixed = np.zeros(shape, dtype=np.bool_)
    fixed[0, 0] = True

    result = SlopeEnvelope(1.0).limit(np.zeros(shape), np.full(shape, change), fixed)

    np.testing.assert_allclose(np.sign(change) * np.minimum(np.arange(41.0), abs(change)), result[0])


def test_limit_keeps_the_given_grids_unchanged() -> None:
    terrain, shaped = np.zeros(ENVELOPE_GRID_SHAPE), np.full(ENVELOPE_GRID_SHAPE, 9.0)
    fixed = np.zeros(ENVELOPE_GRID_SHAPE, dtype=np.bool_)
    fixed[2, 2] = True

    SlopeEnvelope(1.0).limit(terrain, shaped, fixed)

    np.testing.assert_array_equal(np.zeros(ENVELOPE_GRID_SHAPE), terrain)
    np.testing.assert_array_equal(np.full(ENVELOPE_GRID_SHAPE, 9.0), shaped)
    assert 1 == int(np.sum(fixed))
