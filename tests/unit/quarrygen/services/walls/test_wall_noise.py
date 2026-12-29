import numpy as np
import pytest

from quarrygen.services.layout.quarry_layout import NoiseLayer
from quarrygen.services.walls.wall_noise import JitteredCells, WallNoise, whole_cells
from tests.constants.walls import CELL_JITTER, CELL_ROWS, CELL_SIZE, RELIEF_LOOP, RELIEF_SEEDS, RELIEF_TOLERANCE

STATIONS = np.linspace(0.0, RELIEF_LOOP, 501)


@pytest.mark.parametrize(("loop", "size", "expected"), [(10.0, 2.0, 5), (10.0, 3.0, 3), (1.0, 30.0, 1)])
def test_whole_cells_is_the_nearest_whole_number_and_at_least_one(loop: float, size: float, expected: int) -> None:
    assert expected == whole_cells(loop, size)


@pytest.mark.parametrize("wavelength", [0.3, 7.0, 300.0])
def test_noise_repeats_after_the_loop_and_stays_within_its_amplitude(wavelength: float) -> None:
    noise = WallNoise(NoiseLayer(5, 2.0, wavelength), RELIEF_LOOP)
    heights = np.linspace(-3.0, 20.0, len(STATIONS))

    values = noise.evaluate(STATIONS, heights)

    np.testing.assert_allclose(values, noise.evaluate(STATIONS + RELIEF_LOOP, heights), atol=RELIEF_TOLERANCE)
    assert bool(np.all(np.abs(values) <= 2.0)) is True


@pytest.mark.parametrize("seed", range(RELIEF_SEEDS))
def test_locate_gives_rising_cells_with_the_distance_to_the_nearer_joint(seed: int) -> None:
    cells = JitteredCells(seed, CELL_SIZE, CELL_JITTER)
    positions = np.linspace(-20.0, 20.0, 4001)

    found, inset = cells.locate(positions, np.full(len(positions), seed, dtype=np.int64))

    joints = np.flatnonzero(np.diff(found))
    distances = np.min(np.abs(positions[:, np.newaxis] - positions[joints]), axis=1)
    inner = (positions > -15.0) & (positions < 15.0)
    assert {0, 1} == set(np.diff(found).tolist())
    np.testing.assert_allclose(distances[inner], inset[inner], atol=0.0101)
    assert bool(np.all(inset >= 0.0)) is True


def test_locate_wraps_the_cells_round_the_loop() -> None:
    cells = JitteredCells(3, CELL_SIZE, CELL_JITTER, RELIEF_LOOP)
    positions = np.linspace(0.05, RELIEF_LOOP - 0.05, 997)

    for row in range(CELL_ROWS):
        rows = np.full(len(positions), row, dtype=np.int64)
        here, inset = cells.locate(positions, rows)
        round_again, inset_again = cells.locate(positions + RELIEF_LOOP, rows)

        np.testing.assert_array_equal(here, round_again)
        np.testing.assert_allclose(inset, inset_again, atol=RELIEF_TOLERANCE)
        assert set(range(int(RELIEF_LOOP / CELL_SIZE))) == set(here.tolist())
