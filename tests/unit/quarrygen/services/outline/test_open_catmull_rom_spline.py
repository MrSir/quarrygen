import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.outline.open_catmull_rom_spline import OpenCatmullRomSpline
from tests.constants.forest import OPEN_SPLINE_BAD_POINTS, OPEN_SPLINE_POINTS
from tests.constants.layout import FLOAT_TOLERANCE, TANGENT_STEP, TANGENT_TOLERANCE

POINTS = np.array(OPEN_SPLINE_POINTS)


def unit_tangent(spline: OpenCatmullRomSpline, segment: int, fraction: float) -> FloatArray:
    ends = spline.evaluate(segment, np.array([fraction - TANGENT_STEP, fraction + TANGENT_STEP]))
    step = ends[1] - ends[0]
    return np.asarray(step / np.linalg.norm(step), dtype=np.float64)


def test_segment_count_is_one_less_than_the_points() -> None:
    assert len(POINTS) - 1 == OpenCatmullRomSpline(POINTS).segment_count


@pytest.mark.parametrize("segment", range(len(OPEN_SPLINE_POINTS) - 1))
def test_evaluate_passes_through_the_control_points_without_closing(segment: int) -> None:
    ends = OpenCatmullRomSpline(POINTS).evaluate(segment, np.array([0.0, 1.0]))

    np.testing.assert_allclose(POINTS[segment : segment + 2], ends, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("segment", range(len(OPEN_SPLINE_POINTS) - 2))
def test_evaluate_has_a_continuous_direction_at_the_inner_points(segment: int) -> None:
    spline = OpenCatmullRomSpline(POINTS)

    np.testing.assert_allclose(
        unit_tangent(spline, segment, 1.0), unit_tangent(spline, segment + 1, 0.0), atol=TANGENT_TOLERANCE
    )


def test_evaluate_of_two_points_is_the_straight_line_between_them() -> None:
    result = OpenCatmullRomSpline(np.array([[0.0, 0.0], [10.0, 5.0]])).evaluate(0, np.array([0.0, 0.5, 1.0]))

    np.testing.assert_allclose([[0.0, 0.0], [5.0, 2.5], [10.0, 5.0]], result, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("points", OPEN_SPLINE_BAD_POINTS)
def test_rejects_too_few_or_non_finite_control_points(points: tuple[tuple[float, float], ...]) -> None:
    with pytest.raises(ValueError, match="at least 2 finite control points"):
        OpenCatmullRomSpline(np.array(points, dtype=np.float64).reshape(-1, 2))
