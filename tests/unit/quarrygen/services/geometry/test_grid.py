import numpy as np

from quarrygen.services.geometry.grid import vertex_grid
from tests.constants.geometry import GRID_DEPTH, GRID_SPACING, GRID_WIDTH


def test_vertex_grid_shape() -> None:
    expected = (round(GRID_DEPTH / GRID_SPACING) + 1, round(GRID_WIDTH / GRID_SPACING) + 1, 2)

    assert expected == vertex_grid(GRID_WIDTH, GRID_DEPTH, GRID_SPACING).shape


def test_vertex_grid_points_are_column_and_row_times_spacing() -> None:
    grid = vertex_grid(GRID_WIDTH, GRID_DEPTH, GRID_SPACING)
    rows, columns = np.indices(grid.shape[:2])

    np.testing.assert_allclose(np.stack((columns, rows), axis=-1) * GRID_SPACING, grid)


def test_vertex_grid_starts_at_the_origin_and_ends_at_the_far_corner() -> None:
    grid = vertex_grid(GRID_WIDTH, GRID_DEPTH, GRID_SPACING)

    np.testing.assert_allclose([[0.0, 0.0], [GRID_WIDTH, GRID_DEPTH]], [grid[0, 0], grid[-1, -1]])
