import math

import numpy as np
import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.anchors.anchor import AnchorPlacer, heading_degrees
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from tests.constants.build import ANCHOR_GRID_SIZE, ANCHOR_HEADINGS, ANCHOR_PLANE, ANCHOR_POSITION
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.terrain import COARSE_HEIGHT_SPACING


def plane_heights(spacing: float) -> FloatArray:
    base, grade_x, grade_y = ANCHOR_PLANE
    grid = vertex_grid(ANCHOR_GRID_SIZE, ANCHOR_GRID_SIZE, spacing)
    return np.asarray(base + grade_x * grid[..., 0] + grade_y * grid[..., 1], dtype=np.float64)


def plane_height(position: tuple[float, float]) -> float:
    base, grade_x, grade_y = ANCHOR_PLANE
    return base + grade_x * position[0] + grade_y * position[1]


@pytest.mark.parametrize(("end", "expected"), ANCHOR_HEADINGS)
def test_heading_degrees_is_counterclockwise_from_east(end: tuple[float, float], expected: float) -> None:
    assert expected == pytest.approx(heading_degrees(np.array([1.0, 1.0]), np.asarray(end)))


@pytest.mark.parametrize("spacing", [HEIGHT_GRID_SPACING, COARSE_HEIGHT_SPACING])
def test_placer_place_takes_the_height_from_the_grid(spacing: float) -> None:
    result = AnchorPlacer(plane_heights(spacing), spacing).place("start", np.asarray(ANCHOR_POSITION), 30.0)

    assert ("start", *ANCHOR_POSITION, 30.0) == (result.name, result.x, result.y, result.yaw_degrees)
    assert plane_height(ANCHOR_POSITION) == pytest.approx(result.z)


def test_placer_place_uses_the_one_metre_grid_by_default() -> None:
    result = AnchorPlacer(plane_heights(HEIGHT_GRID_SPACING)).place("start", np.asarray(ANCHOR_POSITION), 0.0)

    assert plane_height(ANCHOR_POSITION) == pytest.approx(result.z)


@pytest.mark.parametrize("spacing", [HEIGHT_GRID_SPACING, COARSE_HEIGHT_SPACING])
def test_placer_slope_is_the_ground_gradient_from_central_differences(spacing: float) -> None:
    _, grade_x, grade_y = ANCHOR_PLANE

    result = AnchorPlacer(plane_heights(spacing), spacing).slope(np.asarray(ANCHOR_POSITION))

    assert math.hypot(grade_x, grade_y) == pytest.approx(result)


def test_placer_slope_is_zero_on_flat_ground() -> None:
    flat = np.full_like(plane_heights(HEIGHT_GRID_SPACING), 3.0)

    assert 0.0 == pytest.approx(AnchorPlacer(flat).slope(np.asarray(ANCHOR_POSITION)), abs=FLOAT_TOLERANCE)


def test_placer_chain_faces_each_anchor_at_the_next_and_the_last_like_the_one_before() -> None:
    positions = np.array([[1.0, 1.0], [3.0, 1.0], [3.0, 4.0]])

    result = AnchorPlacer(plane_heights(HEIGHT_GRID_SPACING)).chain(("a", "b", "c"), positions)

    assert [("a", 0.0), ("b", 90.0), ("c", 90.0)] == [
        (anchor.name, pytest.approx(anchor.yaw_degrees)) for anchor in result
    ]
    np.testing.assert_allclose(positions, [[anchor.x, anchor.y] for anchor in result])
    np.testing.assert_allclose([plane_height(tuple(point)) for point in positions], [anchor.z for anchor in result])


def test_placer_chain_of_one_point_faces_east() -> None:
    result = AnchorPlacer(plane_heights(HEIGHT_GRID_SPACING)).chain(("only",), np.array([[2.0, 3.0]]))

    assert [("only", 0.0)] == [(anchor.name, anchor.yaw_degrees) for anchor in result]
