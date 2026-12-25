import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.outline.closed_catmull_rom_spline import ClosedCatmullRomSpline
from tests.constants.layout import FLOAT_TOLERANCE, TANGENT_STEP, TANGENT_TOLERANCE

IRREGULAR_POINTS = np.array([[0.0, 0.0], [40.0, -5.0], [70.0, 20.0], [55.0, 60.0], [10.0, 45.0], [-8.0, 20.0]])


def unit_tangent(spline: ClosedCatmullRomSpline, segment: int, fraction: float) -> FloatArray:
    ends = spline.evaluate(segment, np.array([fraction - TANGENT_STEP, fraction + TANGENT_STEP]))
    step = ends[1] - ends[0]
    return step / np.linalg.norm(step)


def test_control_points(square_points: FloatArray) -> None:
    spline = ClosedCatmullRomSpline(np.array([[0, 0], [1, 0], [0, 1]]))

    np.testing.assert_array_equal(np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]), spline.control_points)
    assert np.float64 == spline.control_points.dtype
    np.testing.assert_array_equal(square_points, ClosedCatmullRomSpline(square_points).control_points)


def test_segment_count(square_points: FloatArray) -> None:
    assert 4 == ClosedCatmullRomSpline(square_points).segment_count


@pytest.mark.parametrize("segment", range(len(IRREGULAR_POINTS)))
def test_evaluate_passes_through_the_control_points(segment: int) -> None:
    spline = ClosedCatmullRomSpline(IRREGULAR_POINTS)

    ends = spline.evaluate(segment, np.array([0.0, 1.0]))

    np.testing.assert_allclose(IRREGULAR_POINTS[segment], ends[0], atol=FLOAT_TOLERANCE)
    np.testing.assert_allclose(IRREGULAR_POINTS[(segment + 1) % len(IRREGULAR_POINTS)], ends[1], atol=FLOAT_TOLERANCE)


def test_evaluate_closes_the_curve() -> None:
    spline = ClosedCatmullRomSpline(IRREGULAR_POINTS)

    np.testing.assert_allclose(
        spline.evaluate(0, np.array([0.0])),
        spline.evaluate(spline.segment_count - 1, np.array([1.0])),
        atol=FLOAT_TOLERANCE,
    )


@pytest.mark.parametrize("segment", range(len(IRREGULAR_POINTS)))
def test_evaluate_has_a_continuous_direction_at_the_control_points(segment: int) -> None:
    spline = ClosedCatmullRomSpline(IRREGULAR_POINTS)
    following = (segment + 1) % spline.segment_count

    np.testing.assert_allclose(
        unit_tangent(spline, segment, 1.0),
        unit_tangent(spline, following, 0.0),
        atol=TANGENT_TOLERANCE,
    )


def test_evaluate_keeps_collinear_points_on_their_line() -> None:
    spline = ClosedCatmullRomSpline(np.array([[0.0, 0.0], [10.0, 0.0], [30.0, 0.0], [45.0, 0.0], [20.0, 20.0]]))

    curve = spline.evaluate(1, np.linspace(0.0, 1.0, 11))

    np.testing.assert_allclose(np.zeros(11), curve[:, 1], atol=FLOAT_TOLERANCE)
    assert bool(np.all(np.diff(curve[:, 0]) > 0.0)) is True


def test_evaluate_uniform_midpoint(square_points: FloatArray) -> None:
    spline = ClosedCatmullRomSpline(square_points, alpha=0.0)
    p0, p1, p2, p3 = square_points[3], square_points[0], square_points[1], square_points[2]

    np.testing.assert_allclose(
        [(-p0 + 9.0 * p1 + 9.0 * p2 - p3) / 16.0],
        spline.evaluate(0, np.array([0.5])),
        atol=FLOAT_TOLERANCE,
    )


def test_evaluate_returns_one_point_per_fraction(square_points: FloatArray) -> None:
    assert (7, 2) == ClosedCatmullRomSpline(square_points).evaluate(2, np.linspace(0.0, 1.0, 7)).shape


def test_evaluate_square_is_symmetric(square_points: FloatArray) -> None:
    spline = ClosedCatmullRomSpline(square_points)
    centre = square_points.mean(axis=0)

    first = spline.evaluate(0, np.array([0.25, 0.5, 0.75])) - centre
    second = spline.evaluate(1, np.array([0.25, 0.5, 0.75])) - centre

    np.testing.assert_allclose(np.column_stack((-first[:, 1], first[:, 0])), second, atol=FLOAT_TOLERANCE)
