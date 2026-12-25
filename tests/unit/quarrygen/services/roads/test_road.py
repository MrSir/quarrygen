import math

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.roads.road import FixedGrade, FollowTerrain, HeightRule, Road
from tests.constants.geometry import BENT_PATH, BENT_PATH_LENGTHS, BUMP_VALUES
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.roads import ROAD_SMOOTHING_LENGTH, ROAD_SURFACES

ROAD = "quarrygen.services.roads.road"
STRAIGHT_WIDTH = 4.0


def bent_path() -> FloatArray:
    return np.asarray(BENT_PATH, dtype=np.float64)


def straight_centreline() -> FloatArray:
    return np.column_stack((np.linspace(0.0, 10.0, 11), np.zeros(11)))


def road(centreline: FloatArray, rule: HeightRule) -> Road:
    return Road("track", ROAD_SURFACES[0], centreline, STRAIGHT_WIDTH, rule)


def test_follow_terrain_open_smooths_the_terrain_under_the_centreline(mocker: pytest_mock.MockerFixture) -> None:
    smoother_class = mocker.patch(f"{ROAD}.MovingAverage")
    terrain = mocker.MagicMock()
    centreline = straight_centreline()

    result = FollowTerrain(terrain, ROAD_SMOOTHING_LENGTH, closed=False).heights(centreline)

    smoother_class.assert_called_once_with(math.ceil(ROAD_SMOOTHING_LENGTH))
    terrain.evaluate.assert_called_once_with(centreline)
    smoother_class.return_value.open.assert_called_once_with(terrain.evaluate.return_value)
    assert smoother_class.return_value.open.return_value == result


def test_follow_terrain_closed_smooths_round_the_ring(mocker: pytest_mock.MockerFixture) -> None:
    smoother_class = mocker.patch(f"{ROAD}.MovingAverage")
    terrain = mocker.MagicMock()

    result = FollowTerrain(terrain, ROAD_SMOOTHING_LENGTH, closed=True).heights(straight_centreline())

    smoother_class.return_value.closed.assert_called_once_with(terrain.evaluate.return_value)
    smoother_class.return_value.open.assert_not_called()
    assert smoother_class.return_value.closed.return_value == result


def test_follow_terrain_window_is_the_smoothing_length_over_the_vertex_spacing(
    mocker: pytest_mock.MockerFixture,
) -> None:
    smoother_class = mocker.patch(f"{ROAD}.MovingAverage")
    centreline = np.column_stack((np.linspace(0.0, 10.0, 6), np.zeros(6)))

    FollowTerrain(mocker.MagicMock(), 5.0, closed=False).heights(centreline)

    smoother_class.assert_called_once_with(3)


def test_follow_terrain_averages_a_bump(mocker: pytest_mock.MockerFixture) -> None:
    terrain = mocker.MagicMock()
    terrain.evaluate.return_value = np.asarray(BUMP_VALUES)
    centreline = np.column_stack((np.arange(5.0), np.zeros(5)))

    result = FollowTerrain(terrain, 3.0, closed=False).heights(centreline)

    np.testing.assert_allclose([0.0, 1.0, 1.0, 1.0, 0.0], result)


def test_fixed_grade_is_linear_in_arc_length() -> None:
    expected = 10.0 - 7.0 * np.asarray(BENT_PATH_LENGTHS) / BENT_PATH_LENGTHS[-1]

    np.testing.assert_allclose(expected, FixedGrade(10.0, 3.0).heights(bent_path()))


def test_fixed_grade_level() -> None:
    np.testing.assert_allclose(np.full(11, 15.0), FixedGrade(15.0, 15.0).heights(straight_centreline()))


def test_heights_uses_the_height_rule(mocker: pytest_mock.MockerFixture) -> None:
    rule = mocker.MagicMock()
    centreline = straight_centreline()

    result = road(centreline, rule).heights()

    rule.heights.assert_called_once_with(centreline)
    assert rule.heights.return_value == result


@pytest.mark.parametrize(
    ("centreline", "expected"),
    [
        (((0.0, 0.0), (5.0, 0.0), (5.0, 5.0), (0.0, 0.0)), True),
        (((0.0, 0.0), (5.0, 0.0), (5.0, 5.0)), False),
    ],
)
def test_is_closed(centreline: tuple[tuple[float, float], ...], expected: bool) -> None:
    assert expected is road(np.asarray(centreline), FixedGrade(0.0, 0.0)).is_closed()


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((5.0, 0.0), True),
        ((-STRAIGHT_WIDTH / 2.0, 3.0), True),
        ((-STRAIGHT_WIDTH / 2.0 - 0.1, 0.0), False),
        ((10.0 + STRAIGHT_WIDTH / 2.0, -3.0), True),
        ((10.0 + STRAIGHT_WIDTH / 2.0 + 0.1, 0.0), False),
    ],
)
def test_between_ends_cuts_an_open_road_half_a_width_past_each_end(point: tuple[float, float], expected: bool) -> None:
    result = road(straight_centreline(), FixedGrade(0.0, 0.0)).between_ends(np.array([point]))

    assert [expected] == result.tolist()


def test_between_ends_of_a_closed_road_is_everywhere() -> None:
    ring = np.array([[0.0, 0.0], [5.0, 0.0], [5.0, 5.0], [0.0, 0.0]])

    result = road(ring, FixedGrade(0.0, 0.0)).between_ends(np.full((2, 3, 2), 100.0))

    np.testing.assert_array_equal(np.ones((2, 3), dtype=np.bool_), result)


def test_between_ends_keeps_the_leading_shape() -> None:
    result = road(straight_centreline(), FixedGrade(0.0, 0.0)).between_ends(np.zeros((2, 3, 2)))

    assert (2, 3) == result.shape


def test_stations() -> None:
    np.testing.assert_allclose(BENT_PATH_LENGTHS, road(bent_path(), FixedGrade(0.0, 0.0)).stations())


def test_length() -> None:
    assert BENT_PATH_LENGTHS[-1] == road(bent_path(), FixedGrade(0.0, 0.0)).length()


@pytest.mark.parametrize(("point", "expected"), [((1.0, 1.0), 1.0), ((5.0, 2.0), 5.0), ((100.0, 100.0), 7.0)])
def test_nearest_station(point: tuple[float, float], expected: float) -> None:
    assert expected == pytest.approx(road(bent_path(), FixedGrade(0.0, 0.0)).nearest_station(np.asarray(point)))


@pytest.mark.parametrize(
    ("station", "expected"),
    [(0.0, (0.0, 0.0)), (1.5, (1.5, 0.0)), (5.0, (3.0, 2.0)), (-1.0, (0.0, 0.0)), (9.0, (3.0, 4.0))],
)
def test_point_at(station: float, expected: tuple[float, float]) -> None:
    np.testing.assert_allclose(expected, road(bent_path(), FixedGrade(0.0, 0.0)).point_at(station))


@pytest.mark.parametrize(("station", "expected"), [(0.0, 10.0), (3.0, 7.0), (5.0, 5.0), (7.0, 3.0)])
def test_height_at(station: float, expected: float) -> None:
    assert expected == pytest.approx(road(bent_path(), FixedGrade(10.0, 3.0)).height_at(station), abs=FLOAT_TOLERANCE)
