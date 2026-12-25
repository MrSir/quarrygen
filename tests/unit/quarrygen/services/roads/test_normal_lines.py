import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from tests.constants.layout import CIRCLE_CENTRE, CIRCLE_RADIUS, FLOAT_TOLERANCE, SPACING_TOLERANCE
from tests.constants.roads import ROAD_CIRCLE_VERTEX_COUNT


def circle(clockwise: bool) -> FloatArray:
    angles = np.linspace(0.0, 2.0 * np.pi, ROAD_CIRCLE_VERTEX_COUNT + 1)
    angles[-1] = 0.0
    if clockwise:
        angles = -angles
    return np.column_stack(
        (CIRCLE_CENTRE[0] + CIRCLE_RADIUS * np.cos(angles), CIRCLE_CENTRE[1] + CIRCLE_RADIUS * np.sin(angles)),
    )


def radii(points: FloatArray) -> FloatArray:
    return np.asarray(np.linalg.norm(points - np.asarray(CIRCLE_CENTRE), axis=-1), dtype=np.float64)


def test_count_is_one_line_per_outline_sample() -> None:
    assert ROAD_CIRCLE_VERTEX_COUNT == NormalLines(circle(False)).count


@pytest.mark.parametrize("clockwise", [False, True])
@pytest.mark.parametrize(("offset", "radius"), [(10.0, CIRCLE_RADIUS - 10.0), (-18.0, CIRCLE_RADIUS + 18.0)])
def test_points_move_inwards_by_a_positive_offset(clockwise: bool, offset: float, radius: float) -> None:
    indices = np.arange(0, ROAD_CIRCLE_VERTEX_COUNT, 37)

    points = NormalLines(circle(clockwise)).points(indices, np.full(len(indices), offset))

    np.testing.assert_allclose(np.full(len(indices), radius), radii(points))


def test_points_at_zero_offset_are_the_outline_samples() -> None:
    polyline = circle(False)
    indices = np.array([0, 5, 99])

    np.testing.assert_allclose(polyline[indices], NormalLines(polyline).points(indices, np.zeros(3)))


@pytest.mark.parametrize("clockwise", [False, True])
@pytest.mark.parametrize(
    ("angle", "expected"), [(0.0, 0.0), (90.0, 90.0), (-90.0, -90.0), (180.0, 180.0), (-179.0, -179.0)]
)
def test_index_at_angle_picks_the_sample_nearest_the_angle_round_the_centre(
    clockwise: bool,
    angle: float,
    expected: float,
) -> None:
    polyline = circle(clockwise)

    index = NormalLines(polyline).index_at_angle(angle, np.asarray(CIRCLE_CENTRE))

    offset = polyline[index] - np.asarray(CIRCLE_CENTRE)
    found = np.degrees(np.arctan2(offset[1], offset[0]))
    assert 0.0 == pytest.approx((found - expected + 180.0) % 360.0 - 180.0, abs=360.0 / ROAD_CIRCLE_VERTEX_COUNT)


@pytest.mark.parametrize(
    ("polyline_clockwise", "walk_clockwise", "expected"),
    [
        (False, False, [0, 1, 2]),
        (False, True, [0, ROAD_CIRCLE_VERTEX_COUNT - 1, ROAD_CIRCLE_VERTEX_COUNT - 2]),
        (True, True, [0, 1, 2]),
        (True, False, [0, ROAD_CIRCLE_VERTEX_COUNT - 1, ROAD_CIRCLE_VERTEX_COUNT - 2]),
    ],
)
def test_walk_follows_the_direction_whatever_the_outline_order(
    polyline_clockwise: bool,
    walk_clockwise: bool,
    expected: list[int],
) -> None:
    assert expected == NormalLines(circle(polyline_clockwise)).walk(0, 3, walk_clockwise).tolist()


@pytest.mark.parametrize("walk_clockwise", [False, True])
def test_walk_turns_round_the_centre_in_the_direction(walk_clockwise: bool) -> None:
    polyline = circle(False)
    indices = NormalLines(polyline).walk(10, 2, walk_clockwise)
    first, second = polyline[indices] - np.asarray(CIRCLE_CENTRE)

    assert walk_clockwise is bool(first[0] * second[1] - first[1] * second[0] < 0.0)


def test_walk_wraps_round_the_join() -> None:
    assert [ROAD_CIRCLE_VERTEX_COUNT - 1, 0, 1] == NormalLines(circle(False)).walk(
        ROAD_CIRCLE_VERTEX_COUNT - 1, 3, clockwise=False
    ).tolist()


def test_ring_closes_on_the_first_line() -> None:
    assert [*range(ROAD_CIRCLE_VERTEX_COUNT), 0] == NormalLines(circle(False)).ring().tolist()


def test_solve_finds_the_zero_on_each_line() -> None:
    lines = NormalLines(circle(False))
    indices = np.array([0, 150, 300])
    targets = np.array([5.0, -12.0, 40.0])

    result = NormalLineSearch(lines).solve(
        lambda points: CIRCLE_RADIUS - radii(points) - targets,
        indices,
        np.full(3, -100.0),
        np.full(3, 100.0),
    )

    np.testing.assert_allclose(targets, result, atol=SPACING_TOLERANCE)


def test_solve_halves_the_bracket_once_per_iteration() -> None:
    lines = NormalLines(circle(False))

    result = NormalLineSearch(lines, 1).solve(
        lambda points: CIRCLE_RADIUS - radii(points) - 5.0,
        np.array([0]),
        np.array([-100.0]),
        np.array([100.0]),
    )

    np.testing.assert_allclose([50.0], result, atol=FLOAT_TOLERANCE)
