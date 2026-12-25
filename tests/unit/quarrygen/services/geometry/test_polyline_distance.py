import math

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.geometry.segments import project_onto_segments
from tests.constants.geometry import BENT_PATH
from tests.constants.layout import FLOAT_TOLERANCE, GRID_MARGIN, RANDOM_POINT_COUNT, RANDOM_SEED, TILE_SIZES


def bent_path() -> FloatArray:
    return np.asarray(BENT_PATH, dtype=np.float64)


def brute_force(polyline: FloatArray, points: FloatArray) -> tuple[FloatArray, FloatArray]:
    starts = polyline[:-1]
    edges = polyline[1:] - polyline[:-1]
    projection = project_onto_segments(points, starts, edges)
    nearest = np.argmin(projection.squared_distances, axis=1)
    rows = np.arange(len(points))
    lengths = np.linalg.norm(edges, axis=1)
    stations = (
        np.concatenate(([0.0], np.cumsum(lengths)))[nearest] + projection.fractions[rows, nearest] * lengths[nearest]
    )
    return np.sqrt(projection.squared_distances[rows, nearest]), stations


@pytest.mark.parametrize(
    ("point", "distance", "station"),
    [
        ((1.0, 1.0), 1.0, 1.0),
        ((5.0, 2.0), 2.0, 5.0),
        ((3.0, 6.0), 2.0, 7.0),
        ((-2.0, 0.0), 2.0, 0.0),
        ((3.0, 0.0), 0.0, 3.0),
    ],
)
def test_project_open_path(point: tuple[float, float], distance: float, station: float) -> None:
    projection = PolylineDistance(bent_path()).project(np.array([point]), math.inf)

    np.testing.assert_allclose([[distance], [station]], [projection.distances, projection.stations])


def test_project_closed_path_measures_the_station_round_the_ring() -> None:
    square = np.array([[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0], [0.0, 0.0]])

    projection = PolylineDistance(square).project(np.array([[-1.0, 2.0], [2.0, 3.0]]), math.inf)

    np.testing.assert_allclose([[1.0, 1.0], [14.0, 10.0]], [projection.distances, projection.stations])


def test_project_beyond_the_reach_of_the_point_tile_is_infinitely_far() -> None:
    projection = PolylineDistance(bent_path(), 1.0).project(np.array([[-10.0, 0.0], [1.0, 1.0]]), 2.0)

    np.testing.assert_allclose([[math.inf, 1.0], [0.0, 1.0]], [projection.distances, projection.stations])


@pytest.mark.parametrize("tile_size", TILE_SIZES)
def test_project_matches_brute_force(tile_size: float, dense_circle_polyline: FloatArray) -> None:
    lower = dense_circle_polyline.min(axis=0) - GRID_MARGIN
    upper = dense_circle_polyline.max(axis=0) + GRID_MARGIN
    points = np.random.default_rng(RANDOM_SEED).uniform(lower, upper, size=(RANDOM_POINT_COUNT, 2))
    expected_distances, expected_stations = brute_force(dense_circle_polyline, points)

    projection = PolylineDistance(dense_circle_polyline, tile_size).project(points, math.inf)

    np.testing.assert_allclose(expected_distances, projection.distances, atol=FLOAT_TOLERANCE)
    np.testing.assert_allclose(expected_stations, projection.stations, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("shape", [(3, 4, 2), (2,), (5, 2)])
def test_project_keeps_the_leading_shape(shape: tuple[int, ...]) -> None:
    projection = PolylineDistance(bent_path()).project(np.ones(shape), math.inf)

    assert [shape[:-1], shape[:-1]] == [projection.distances.shape, projection.stations.shape]
