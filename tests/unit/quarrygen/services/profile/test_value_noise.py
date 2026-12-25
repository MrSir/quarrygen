import numpy as np
import pytest

from quarrygen.constants import NOISE_MAX_SEED
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import NoiseLayer
from quarrygen.services.profile.value_noise import ValueNoise2D
from tests.constants.geometry import (
    NOISE_AMPLITUDE,
    NOISE_AREA,
    NOISE_CONTINUITY_STEP,
    NOISE_CONTINUITY_TOLERANCE,
    NOISE_GRID_STEP,
    NOISE_LATTICE_CELL_RANGE,
    NOISE_MIN_SPREAD_SHARE,
    NOISE_OTHER_SEED,
    NOISE_SEED,
    NOISE_SHAPE,
    NOISE_SINGLE_POINT_COUNT,
    NOISE_WAVELENGTH,
)
from tests.constants.layout import RANDOM_POINT_COUNT, RANDOM_SEED
from tests.constants.terrain import DERIVATIVE_STEP, DERIVATIVE_TOLERANCE


def noise(
    seed: int = NOISE_SEED, amplitude: float = NOISE_AMPLITUDE, wavelength: float = NOISE_WAVELENGTH
) -> ValueNoise2D:
    return ValueNoise2D(NoiseLayer(seed, amplitude, wavelength))


def area_grid() -> FloatArray:
    return vertex_grid(NOISE_AREA, NOISE_AREA, NOISE_GRID_STEP) - NOISE_AREA / 2.0


def random_points() -> FloatArray:
    return np.random.default_rng(RANDOM_SEED).uniform(-NOISE_AREA, NOISE_AREA, (RANDOM_POINT_COUNT, 2))


def test_evaluate_repeats_for_the_same_seed() -> None:
    np.testing.assert_array_equal(noise().evaluate(area_grid()), noise().evaluate(area_grid()))


def test_evaluate_changes_with_the_seed() -> None:
    assert np.array_equal(noise().evaluate(area_grid()), noise(NOISE_OTHER_SEED).evaluate(area_grid())) is False


def test_evaluate_does_not_depend_on_the_grid_queried() -> None:
    grid = area_grid()
    rows = np.random.default_rng(RANDOM_SEED).integers(0, grid.shape[0], RANDOM_POINT_COUNT)
    columns = np.random.default_rng(RANDOM_SEED + 1).integers(0, grid.shape[1], RANDOM_POINT_COUNT)

    np.testing.assert_array_equal(noise().evaluate(grid)[rows, columns], noise().evaluate(grid[rows, columns]))


def test_evaluate_one_point_matches_the_batch() -> None:
    points = random_points()
    batch = noise().evaluate(points)

    np.testing.assert_array_equal(
        batch[:NOISE_SINGLE_POINT_COUNT],
        [float(noise().evaluate(point)) for point in points[:NOISE_SINGLE_POINT_COUNT]],
    )


def test_evaluate_with_zero_amplitude_is_zero() -> None:
    np.testing.assert_array_equal(np.zeros(NOISE_SHAPE), noise(amplitude=0.0).evaluate(np.ones((*NOISE_SHAPE, 2))))


def test_evaluate_stays_within_the_amplitude() -> None:
    assert float(np.abs(noise().evaluate(random_points())).max()) <= NOISE_AMPLITUDE


def test_evaluate_varies_over_an_area() -> None:
    assert float(np.ptp(noise().evaluate(area_grid()))) >= NOISE_MIN_SPREAD_SHARE * NOISE_AMPLITUDE


def test_evaluate_scales_with_the_amplitude() -> None:
    points = random_points()

    np.testing.assert_allclose(2.0 * noise().evaluate(points), noise(amplitude=2.0 * NOISE_AMPLITUDE).evaluate(points))


def test_evaluate_stretches_with_the_wavelength() -> None:
    points = random_points()

    np.testing.assert_allclose(
        noise(wavelength=1.0).evaluate(points / NOISE_WAVELENGTH),
        noise().evaluate(points),
        atol=NOISE_CONTINUITY_TOLERANCE,
    )


@pytest.mark.parametrize("axis", [0, 1])
def test_evaluate_is_continuous_across_cell_edges(axis: int) -> None:
    edges = (
        np.full((RANDOM_POINT_COUNT, 2), NOISE_WAVELENGTH) * np.arange(RANDOM_POINT_COUNT)[:, np.newaxis] % NOISE_AREA
    )
    nudge = np.zeros(2)
    nudge[axis] = NOISE_CONTINUITY_STEP

    np.testing.assert_allclose(
        noise().evaluate(edges - nudge),
        noise().evaluate(edges + nudge),
        atol=NOISE_CONTINUITY_TOLERANCE,
    )


@pytest.mark.parametrize("axis", [0, 1])
def test_evaluate_is_flat_at_lattice_points(axis: int) -> None:
    lattice = NOISE_WAVELENGTH * np.random.default_rng(RANDOM_SEED).integers(
        -NOISE_LATTICE_CELL_RANGE, NOISE_LATTICE_CELL_RANGE, (RANDOM_POINT_COUNT, 2)
    )
    nudge = np.zeros(2)
    nudge[axis] = DERIVATIVE_STEP
    slopes = (noise().evaluate(lattice + nudge) - noise().evaluate(lattice - nudge)) / (2.0 * DERIVATIVE_STEP)

    np.testing.assert_allclose(np.zeros(RANDOM_POINT_COUNT), slopes, atol=DERIVATIVE_TOLERANCE)


def test_evaluate_keeps_the_point_shape() -> None:
    assert NOISE_SHAPE == noise().evaluate(np.ones((*NOISE_SHAPE, 2))).shape


def test_evaluate_accepts_the_largest_seed() -> None:
    values = noise(NOISE_MAX_SEED).evaluate(random_points())

    assert [True, True] == [bool(np.isfinite(values).all()), bool(np.abs(values).max() <= NOISE_AMPLITUDE)]
