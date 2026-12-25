import math

import numpy as np
import pytest_mock

from quarrygen.constants import ROAD_PATH_SMOOTHING_LENGTH, ROAD_SAMPLE_SPACING
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.roads.road_paths import RoadPaths
from tests.constants.layout import COARSE_SPACING, FLOAT_TOLERANCE, SPACING_TOLERANCE

ROAD_PATHS = "quarrygen.services.roads.road_paths"


def straight_line() -> FloatArray:
    return np.array([[0.0, 0.0], [10.0, 0.0], [20.0, 0.0]])


def steps(path: FloatArray) -> FloatArray:
    return np.asarray(np.linalg.norm(np.diff(path, axis=0), axis=1), dtype=np.float64)


def test_spacing_defaults_to_the_road_sample_spacing(mocker: pytest_mock.MockerFixture) -> None:
    assert ROAD_SAMPLE_SPACING == RoadPaths(mocker.MagicMock()).spacing


def test_smoothing_window_is_the_smoothing_length_over_the_spacing(mocker: pytest_mock.MockerFixture) -> None:
    smoother_class = mocker.patch(f"{ROAD_PATHS}.MovingAverage")

    RoadPaths(mocker.MagicMock(), COARSE_SPACING)

    smoother_class.assert_called_once_with(math.ceil(ROAD_PATH_SMOOTHING_LENGTH / COARSE_SPACING))


def test_polyline_resamples_a_straight_line_at_the_spacing(mocker: pytest_mock.MockerFixture) -> None:
    path = RoadPaths(mocker.MagicMock()).polyline(straight_line())

    np.testing.assert_allclose(np.column_stack((np.arange(21.0), np.zeros(21))), path, atol=FLOAT_TOLERANCE)


def test_polyline_keeps_the_ends_and_smooths_a_corner(mocker: pytest_mock.MockerFixture) -> None:
    corner = np.array([[0.0, 0.0], [20.0, 0.0], [20.0, 20.0]])

    path = RoadPaths(mocker.MagicMock()).polyline(corner)

    np.testing.assert_allclose([corner[0], corner[-1]], [path[0], path[-1]], atol=FLOAT_TOLERANCE)
    assert float(np.min(np.linalg.norm(path - corner[1], axis=1))) > 1.0


def test_open_takes_the_points_on_the_normal_lines(mocker: pytest_mock.MockerFixture) -> None:
    lines = mocker.MagicMock()
    lines.points.return_value = straight_line()
    indices = np.array([3, 4, 5])
    offsets = np.array([1.0, 2.0, 3.0])

    path = RoadPaths(lines).open(indices, offsets)

    lines.points.assert_called_once_with(indices, offsets)
    np.testing.assert_allclose([0.0, 20.0], [path[0, 0], path[-1, 0]])


def test_ring_closes_the_offsets_round_the_lines(mocker: pytest_mock.MockerFixture) -> None:
    lines = mocker.MagicMock()
    lines.ring.return_value = np.array([0, 1, 2, 0])
    lines.points.return_value = np.array([[0.0, 0.0], [20.0, 0.0], [20.0, 20.0], [0.0, 0.0]])

    path = RoadPaths(lines).ring(np.array([1.0, 2.0, 3.0]))

    np.testing.assert_array_equal([0, 1, 2, 0], lines.points.call_args.args[0])
    np.testing.assert_allclose([1.0, 2.0, 3.0, 1.0], lines.points.call_args.args[1])
    np.testing.assert_allclose(path[0], path[-1])
    assert float(np.max(steps(path))) <= ROAD_SAMPLE_SPACING + SPACING_TOLERANCE
