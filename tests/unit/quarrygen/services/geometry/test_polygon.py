import math

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polygon import polar_angles, polygon_centroid
from tests.constants.geometry import (
    L_SHAPE_CENTROID,
    L_SHAPE_POLYLINE,
    NOISE_SHAPE,
    TRIANGLE_CENTROID,
    TRIANGLE_POLYLINE,
)
from tests.constants.layout import UNIT_SQUARE_ORIGIN, UNIT_SQUARE_SIDE


def test_polygon_centroid_of_a_square(square_polyline: FloatArray) -> None:
    expected = np.asarray(UNIT_SQUARE_ORIGIN) + UNIT_SQUARE_SIDE / 2.0

    np.testing.assert_allclose(expected, polygon_centroid(square_polyline))


def test_polygon_centroid_does_not_depend_on_the_winding(square_polyline: FloatArray) -> None:
    np.testing.assert_allclose(polygon_centroid(square_polyline), polygon_centroid(square_polyline[::-1].copy()))


@pytest.mark.parametrize(
    ("polyline", "expected"),
    [(TRIANGLE_POLYLINE, TRIANGLE_CENTROID), (L_SHAPE_POLYLINE, L_SHAPE_CENTROID)],
)
def test_polygon_centroid_is_the_area_centroid(
    polyline: tuple[tuple[float, float], ...],
    expected: tuple[float, float],
) -> None:
    np.testing.assert_allclose(expected, polygon_centroid(np.asarray(polyline)))


@pytest.mark.parametrize(
    ("offset", "expected"),
    [
        ((5.0, 0.0), 0.0),
        ((3.0, 3.0), math.pi / 4.0),
        ((0.0, 2.0), math.pi / 2.0),
        ((-4.0, 0.0), math.pi),
        ((0.0, -1.0), -math.pi / 2.0),
    ],
)
def test_polar_angles_run_counter_clockwise_from_east(offset: tuple[float, float], expected: float) -> None:
    centre = np.asarray(UNIT_SQUARE_ORIGIN)

    assert expected == pytest.approx(float(polar_angles(centre + np.asarray(offset), centre)))


def test_polar_angles_keep_the_point_shape() -> None:
    points = np.ones((*NOISE_SHAPE, 2))

    assert NOISE_SHAPE == polar_angles(points, np.zeros(2)).shape
