import numpy as np
import pytest

from quarrygen.services.geometry.arrays import BoolArray, FloatArray, Int64Array
from quarrygen.services.walls.bisection_grid import BisectionGrid
from tests.constants.walls import GRID_BLOCK, GRID_CELLS, GRID_SEEDS


def grid() -> BisectionGrid:
    return BisectionGrid(*GRID_CELLS, GRID_BLOCK)


def random_mask(seed: int, share: float) -> BoolArray:
    return np.random.default_rng(seed).random(grid().shape) < share


def doubled_areas(triangles: Int64Array) -> Int64Array:
    across, beyond = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    return np.asarray(across[:, 0] * beyond[:, 1] - across[:, 1] * beyond[:, 0], dtype=np.int64)


def flat_points() -> FloatArray:
    rows, columns = np.indices(grid().shape, dtype=np.float64)
    return np.stack([columns, 2.0 * rows, 0.5 * columns - rows], axis=-1)


@pytest.mark.parametrize("block", [-4, 0, 1, 3, 6])
def test_init_rejects_a_block_that_is_no_power_of_two(block: int) -> None:
    with pytest.raises(ValueError, match="must be a power of 2"):
        BisectionGrid(12, 12, block)


@pytest.mark.parametrize(("rows", "columns"), [(0, 8), (8, 0), (4, 8), (12, 8), (8, 12), (-8, 8)])
def test_init_rejects_cells_that_are_no_whole_number_of_blocks(rows: int, columns: int) -> None:
    with pytest.raises(ValueError, match="not a whole number of 8 cell blocks"):
        BisectionGrid(rows, columns, GRID_BLOCK)


def test_triangles_without_splits_are_four_per_block() -> None:
    found = grid().triangles(grid().closed(np.zeros(grid().shape, dtype=np.bool_)))

    assert 4 * GRID_CELLS[0] * GRID_CELLS[1] // GRID_BLOCK**2 == grid().base_triangle_count() == len(found)


def test_triangles_with_every_split_are_two_per_cell() -> None:
    found = grid().triangles(np.ones(grid().shape, dtype=np.bool_))

    assert 2 * GRID_CELLS[0] * GRID_CELLS[1] == len(found)


@pytest.mark.parametrize("seed", range(GRID_SEEDS))
def test_triangles_of_a_closed_mask_cover_the_grid_once_without_gaps(seed: int) -> None:
    triangles = grid().triangles(grid().closed(random_mask(seed, 0.05)))
    areas = doubled_areas(triangles)
    numbers = triangles[..., 0] * grid().shape[1] + triangles[..., 1]
    edges = np.sort(np.concatenate([numbers[:, [0, 1]], numbers[:, [1, 2]], numbers[:, [2, 0]]]), axis=1)
    ends, counts = np.unique(edges, axis=0, return_counts=True)
    rows, columns = np.divmod(ends, grid().shape[1])
    on_border = [
        np.all(places == edge, axis=1)
        for places, edge in zip((rows, rows, columns, columns), (0, 16, 0, 24), strict=True)
    ]

    assert bool(np.all(areas > 0) or np.all(areas < 0)) is True
    assert 2 * GRID_CELLS[0] * GRID_CELLS[1] == abs(int(np.sum(areas)))
    np.testing.assert_array_equal(np.where(np.any(on_border, axis=0), 1, 2), counts)


@pytest.mark.parametrize("seed", range(GRID_SEEDS))
def test_split_gain_counts_the_triangles_a_closed_mask_adds(seed: int) -> None:
    active = grid().closed(random_mask(seed, 0.05))

    assert grid().base_triangle_count() + int(np.sum(grid().split_gain()[active])) == len(grid().triangles(active))


@pytest.mark.parametrize("seed", range(GRID_SEEDS))
def test_active_never_splits_where_it_is_not_allowed(seed: int) -> None:
    allowed = random_mask(seed, 0.7)
    base = grid().closed(np.zeros(grid().shape, dtype=np.bool_))
    importance = np.random.default_rng(seed + GRID_SEEDS).random(grid().shape)

    active = grid().active(importance, 0.5, allowed)

    assert bool(np.any(active & ~allowed & ~base)) is False
    np.testing.assert_array_equal(grid().closed(active), active)


def test_errors_are_zero_on_a_plane() -> None:
    np.testing.assert_allclose(0.0, grid().errors(flat_points()), atol=1e-12)


def test_errors_are_the_distance_to_the_middle_of_the_split_edge() -> None:
    points = flat_points()
    points[5, 7, 2] += 3.0

    assert 3.0 == pytest.approx(float(grid().errors(points)[5, 7]))


@pytest.mark.parametrize("seed", range(GRID_SEEDS))
def test_spread_up_makes_every_threshold_a_closed_mask(seed: int) -> None:
    importance = grid().spread_up(np.random.default_rng(seed).random(grid().shape))
    base = grid().closed(np.zeros(grid().shape, dtype=np.bool_))

    for threshold in (0.2, 0.5, 0.9):
        np.testing.assert_array_equal(grid().closed(importance > threshold), (importance > threshold) | base)
