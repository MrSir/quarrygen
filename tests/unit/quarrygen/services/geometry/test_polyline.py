import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline import (
    MovingAverage,
    cumulative_lengths,
    point_at,
    points_at,
    polyline_between,
    resample_polyline,
    truncate_polyline,
)
from tests.constants.features import POLYLINE_BETWEEN_PATHS, POLYLINE_BETWEEN_STATIONS
from tests.constants.geometry import (
    BENT_PATH,
    BENT_PATH_LENGTHS,
    BENT_PATH_POINTS,
    BENT_PATH_STATIONS,
    BUMP_VALUES,
    SMOOTHING_WINDOWS,
    SPIKE_VALUES,
)
from tests.constants.layout import FLOAT_TOLERANCE


def bent_path() -> FloatArray:
    return np.asarray(BENT_PATH, dtype=np.float64)


def test_cumulative_lengths() -> None:
    np.testing.assert_allclose(BENT_PATH_LENGTHS, cumulative_lengths(bent_path()))


def test_cumulative_lengths_of_a_single_point() -> None:
    np.testing.assert_allclose([0.0], cumulative_lengths(bent_path()[:1]))


def test_resample_polyline_places_points_at_the_spacing_along_the_path() -> None:
    expected = [[0.0, 0.0], [1.0, 0.0], [2.0, 0.0], [3.0, 0.0], [3.0, 1.0], [3.0, 2.0], [3.0, 3.0], [3.0, 4.0]]

    np.testing.assert_allclose(expected, resample_polyline(bent_path(), 1.0), atol=FLOAT_TOLERANCE)


def test_resample_polyline_rounds_the_span_count_up_and_spaces_evenly() -> None:
    result = resample_polyline(bent_path(), 3.0)

    np.testing.assert_allclose([[0.0, 0.0], [7.0 / 3.0, 0.0], [3.0, 5.0 / 3.0], [3.0, 4.0]], result)


def test_resample_polyline_keeps_both_ends_when_the_spacing_is_longer_than_the_path() -> None:
    np.testing.assert_allclose([[0.0, 0.0], [3.0, 4.0]], resample_polyline(bent_path(), 100.0))


@pytest.mark.parametrize(
    ("length", "expected"),
    [
        (5.0, [[0.0, 0.0], [3.0, 0.0], [3.0, 2.0]]),
        (3.0, [[0.0, 0.0], [3.0, 0.0]]),
        (1.5, [[0.0, 0.0], [1.5, 0.0]]),
        (7.0, [[0.0, 0.0], [3.0, 0.0], [3.0, 4.0]]),
    ],
)
def test_truncate_polyline(length: float, expected: list[list[float]]) -> None:
    np.testing.assert_allclose(expected, truncate_polyline(bent_path(), length))


def test_moving_average_open_averages_the_inside() -> None:
    np.testing.assert_allclose([0.0, 1.0, 1.0, 1.0, 0.0], MovingAverage(3).open(np.asarray(BUMP_VALUES)))


def test_moving_average_open_keeps_the_end_values() -> None:
    result = MovingAverage(3).open(np.asarray(SPIKE_VALUES))

    np.testing.assert_allclose([SPIKE_VALUES[0], SPIKE_VALUES[-1]], [result[0], result[-1]])


@pytest.mark.parametrize("window", SMOOTHING_WINDOWS)
def test_moving_average_open_keeps_a_straight_run(window: int) -> None:
    values = np.linspace(-2.0, 5.0, 7)

    np.testing.assert_allclose(values, MovingAverage(window).open(values), atol=FLOAT_TOLERANCE)


def test_moving_average_open_keeps_a_straight_polyline() -> None:
    points = np.column_stack((np.linspace(0.0, 10.0, 11), np.linspace(5.0, -5.0, 11)))

    np.testing.assert_allclose(points, MovingAverage(5).open(points), atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("window", [0, 1])
def test_moving_average_open_without_a_window_copies(window: int) -> None:
    values = np.asarray(SPIKE_VALUES)

    result = MovingAverage(window).open(values)

    np.testing.assert_array_equal(values, result)
    assert result is not values


def test_moving_average_open_copies_a_single_value() -> None:
    np.testing.assert_array_equal([4.0], MovingAverage(5).open(np.array([4.0])))


def test_moving_average_closed_averages_the_inside() -> None:
    np.testing.assert_allclose(
        [0.0, 1.0, 1.0, 1.0, 0.0, 0.0],
        MovingAverage(3).closed(np.asarray([*BUMP_VALUES, BUMP_VALUES[0]])),
    )


def test_moving_average_closed_wraps_round_the_join() -> None:
    np.testing.assert_allclose([1.0, 1.0, 0.0, 0.0, 1.0, 1.0], MovingAverage(3).closed(np.array([3.0, 0, 0, 0, 0, 3])))


@pytest.mark.parametrize("window", SMOOTHING_WINDOWS)
def test_moving_average_closed_keeps_the_ring_closed_and_its_mean(window: int) -> None:
    values = np.asarray([*SPIKE_VALUES, SPIKE_VALUES[0]])

    result = MovingAverage(window).closed(values)

    assert [result[0], float(np.mean(values[:-1]))] == pytest.approx([result[-1], float(np.mean(result[:-1]))])


def test_moving_average_closed_without_a_window_copies() -> None:
    values = np.asarray([*SPIKE_VALUES, SPIKE_VALUES[0]])

    result = MovingAverage(0).closed(values)

    np.testing.assert_array_equal(values, result)
    assert result is not values


@pytest.mark.parametrize(
    ("stations", "expected"), list(zip(POLYLINE_BETWEEN_STATIONS, POLYLINE_BETWEEN_PATHS, strict=True))
)
def test_polyline_between_keeps_the_part_between_two_arc_lengths(
    stations: tuple[float, float], expected: tuple[tuple[float, float], ...]
) -> None:
    np.testing.assert_allclose(expected, polyline_between(bent_path(), *stations), atol=FLOAT_TOLERANCE)


def test_points_at_interpolates_along_the_path_and_clamps_past_its_ends() -> None:
    np.testing.assert_allclose(BENT_PATH_POINTS, points_at(bent_path(), np.asarray(BENT_PATH_STATIONS)))


@pytest.mark.parametrize(("station", "expected"), list(zip(BENT_PATH_STATIONS, BENT_PATH_POINTS, strict=True)))
def test_point_at_is_the_one_point_at_the_station(station: float, expected: tuple[float, float]) -> None:
    np.testing.assert_allclose(expected, point_at(bent_path(), station))
