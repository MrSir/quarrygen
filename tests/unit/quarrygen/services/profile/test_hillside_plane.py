import numpy as np
import pytest

from quarrygen.services.layout.quarry_layout import Hillside
from quarrygen.services.profile.hillside_plane import HillsidePlane
from tests.constants.geometry import NOISE_AREA, NOISE_SHAPE
from tests.constants.layout import FLOAT_TOLERANCE, RANDOM_POINT_COUNT, RANDOM_SEED
from tests.constants.terrain import (
    DIAMOND_POLYLINE,
    NORTH_NORTH_EAST,
    PLANE_ACROSS_OFFSET,
    PLANE_BASE_POINT,
    PLANE_GRADE,
    PLANE_SCALED_UPHILL_DIRECTION,
    PLANE_UPHILL_DIRECTION,
    PLANE_UPHILL_OFFSET,
    PLANE_UPHILL_RISE,
)


def plane(direction: tuple[float, float] = PLANE_UPHILL_DIRECTION) -> HillsidePlane:
    return HillsidePlane(PLANE_GRADE, np.asarray(direction), np.asarray(PLANE_BASE_POINT))


@pytest.mark.parametrize(
    ("offset", "expected"),
    [
        ((0.0, 0.0), 0.0),
        (PLANE_UPHILL_OFFSET, PLANE_UPHILL_RISE),
        (tuple(-value for value in PLANE_UPHILL_OFFSET), -PLANE_UPHILL_RISE),
        (PLANE_ACROSS_OFFSET, 0.0),
    ],
)
def test_rise_is_the_grade_times_the_distance_uphill_of_the_base_point(
    offset: tuple[float, float],
    expected: float,
) -> None:
    point = np.asarray(PLANE_BASE_POINT) + np.asarray(offset)

    assert expected == pytest.approx(float(plane().rise(point)), abs=FLOAT_TOLERANCE)


def test_rise_does_not_depend_on_the_direction_length() -> None:
    points = np.asarray(PLANE_BASE_POINT) + np.random.default_rng(RANDOM_SEED).uniform(
        -NOISE_AREA, NOISE_AREA, (RANDOM_POINT_COUNT, 2)
    )

    np.testing.assert_allclose(plane().rise(points), plane(PLANE_SCALED_UPHILL_DIRECTION).rise(points))


def test_rise_keeps_the_point_shape() -> None:
    assert NOISE_SHAPE == plane().rise(np.zeros((*NOISE_SHAPE, 2))).shape


@pytest.mark.parametrize(
    ("direction", "lowest_index"),
    [((0.0, 1.0), 0), ((1.0, 0.0), 3), ((0.0, -1.0), 2), (NORTH_NORTH_EAST, 0)],
)
def test_through_lowest_vertex_puts_zero_rise_at_the_lowest_vertex(
    direction: tuple[float, float],
    lowest_index: int,
) -> None:
    polyline = np.asarray(DIAMOND_POLYLINE)

    rise = HillsidePlane.through_lowest_vertex(Hillside(PLANE_GRADE, direction), polyline).rise(polyline)

    assert (0.0, 0.0) == (
        pytest.approx(float(rise[lowest_index]), abs=FLOAT_TOLERANCE),
        pytest.approx(float(np.min(rise))),
    )


def test_through_lowest_vertex_rises_uphill() -> None:
    polyline = np.asarray(DIAMOND_POLYLINE)

    rise = HillsidePlane.through_lowest_vertex(Hillside(PLANE_GRADE, (0.0, 1.0)), polyline).rise(polyline)

    np.testing.assert_allclose(PLANE_GRADE * (polyline[:, 1] - np.min(polyline[:, 1])), rise)


def test_through_lowest_vertex_of_a_flat_hillside_is_level() -> None:
    polyline = np.asarray(DIAMOND_POLYLINE)

    np.testing.assert_allclose(
        np.zeros(len(polyline)),
        HillsidePlane.through_lowest_vertex(Hillside.flat(), polyline).rise(polyline),
    )
