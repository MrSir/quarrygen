import numpy as np
import pytest
import pytest_mock

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.outline.signed_distance import SignedDistanceField, signed_distance
from tests.constants.layout import (
    CIRCLE_CENTRE,
    CIRCLE_OUTSIDE_OFFSET,
    CIRCLE_RADIUS,
    DENSE_CIRCLE_TOLERANCE,
    FLOAT_TOLERANCE,
    GRID_MARGIN,
    GRID_STEP,
    RANDOM_POINT_COUNT,
    RANDOM_SEED,
    TALL_TILE_SIZE,
    TILE_SIZES,
    UNIT_SQUARE_ORIGIN,
    UNIT_SQUARE_SIDE,
)
from tests.signed_distance_reference import BruteForceSignedDistance

SIGNED_DISTANCE = "quarrygen.services.outline.signed_distance"
NOTCHED_POLYGON = np.array(
    [[0.0, 0.0], [120.0, 0.0], [120.0, 80.0], [70.0, 80.0], [60.0, 30.0], [50.0, 80.0], [0.0, 80.0], [0.0, 0.0]],
)


def grid_around(polyline: FloatArray) -> FloatArray:
    lower = polyline.min(axis=0) - GRID_MARGIN
    upper = polyline.max(axis=0) + GRID_MARGIN
    xs = np.arange(lower[0], upper[0], GRID_STEP)
    ys = np.arange(lower[1], upper[1], GRID_STEP)
    return np.stack(np.meshgrid(xs, ys), axis=-1)


def random_points_around(polyline: FloatArray) -> FloatArray:
    lower = polyline.min(axis=0) - GRID_MARGIN
    upper = polyline.max(axis=0) + GRID_MARGIN
    return np.random.default_rng(RANDOM_SEED).uniform(lower, upper, size=(RANDOM_POINT_COUNT, 2))


def test_evaluate_circle_centre_curve_and_outside(dense_circle_polyline: FloatArray) -> None:
    points = np.array(
        [
            CIRCLE_CENTRE,
            (CIRCLE_CENTRE[0] + CIRCLE_RADIUS, CIRCLE_CENTRE[1]),
            (CIRCLE_CENTRE[0], CIRCLE_CENTRE[1] + CIRCLE_RADIUS + CIRCLE_OUTSIDE_OFFSET),
        ],
    )

    np.testing.assert_allclose(
        [-CIRCLE_RADIUS, 0.0, CIRCLE_OUTSIDE_OFFSET],
        SignedDistanceField(dense_circle_polyline).evaluate(points),
        atol=DENSE_CIRCLE_TOLERANCE,
    )


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((105.0, 205.0), -5.0),
        ((102.0, 205.0), -2.0),
        ((105.0, 209.0), -1.0),
        ((100.0, 205.0), 0.0),
        ((110.0, 210.0), 0.0),
        ((95.0, 205.0), 5.0),
        ((105.0, 213.0), 3.0),
        ((113.0, 214.0), 5.0),
        ((97.0, 196.0), 5.0),
    ],
)
def test_evaluate_square(point: tuple[float, float], expected: float, square_polyline: FloatArray) -> None:
    assert expected == pytest.approx(SignedDistanceField(square_polyline).evaluate(np.array([point]))[0])


@pytest.mark.parametrize("tile_size", TILE_SIZES)
def test_evaluate_matches_brute_force(tile_size: float) -> None:
    points = random_points_around(NOTCHED_POLYGON)

    np.testing.assert_allclose(
        BruteForceSignedDistance(NOTCHED_POLYGON).evaluate(points),
        SignedDistanceField(NOTCHED_POLYGON, tile_size).evaluate(points),
        atol=FLOAT_TOLERANCE,
    )


@pytest.mark.parametrize("tile_size", TILE_SIZES)
def test_evaluate_matches_brute_force_on_a_dense_circle(tile_size: float, dense_circle_polyline: FloatArray) -> None:
    points = grid_around(dense_circle_polyline)[::4, ::4]

    np.testing.assert_allclose(
        BruteForceSignedDistance(dense_circle_polyline).evaluate(points),
        SignedDistanceField(dense_circle_polyline, tile_size).evaluate(points),
        atol=FLOAT_TOLERANCE,
    )


@pytest.mark.parametrize("tile_size", TILE_SIZES)
def test_evaluate_tiling_does_not_change_the_result(tile_size: float) -> None:
    points = grid_around(NOTCHED_POLYGON)

    np.testing.assert_allclose(
        SignedDistanceField(NOTCHED_POLYGON, TALL_TILE_SIZE).evaluate(points),
        SignedDistanceField(NOTCHED_POLYGON, tile_size).evaluate(points),
        atol=FLOAT_TOLERANCE,
    )


def test_evaluate_grid_matches_point_by_point() -> None:
    field = SignedDistanceField(NOTCHED_POLYGON)
    grid = grid_around(NOTCHED_POLYGON)

    pointwise = np.array([[field.evaluate(point[np.newaxis, :])[0] for point in row] for row in grid])

    np.testing.assert_allclose(pointwise, field.evaluate(grid), atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("shape", [(2,), (5, 2), (3, 4, 2), (2, 3, 4, 2)])
def test_evaluate_keeps_the_leading_shape(shape: tuple[int, ...], square_polyline: FloatArray) -> None:
    points = np.full(shape, UNIT_SQUARE_ORIGIN[0] + UNIT_SQUARE_SIDE / 2.0)

    assert shape[:-1] == SignedDistanceField(square_polyline).evaluate(points).shape


def test_evaluate_far_inside_tile_uses_the_centre_sign() -> None:
    big_square = np.array([[0.0, 0.0], [1000.0, 0.0], [1000.0, 1000.0], [0.0, 1000.0], [0.0, 0.0]])
    points = np.array([[500.0, 500.0], [510.0, 505.0], [1500.0, 500.0]])

    np.testing.assert_allclose(
        [-500.0, -490.0, 500.0],
        SignedDistanceField(big_square).evaluate(points),
        atol=FLOAT_TOLERANCE,
    )


def test_signed_distance(square_polyline: FloatArray, mocker: pytest_mock.MockerFixture) -> None:
    field_class = mocker.patch(f"{SIGNED_DISTANCE}.SignedDistanceField")
    points = np.zeros((3, 2))

    result = signed_distance(points, square_polyline)

    field_class.assert_called_once_with(square_polyline)
    field_class.return_value.evaluate.assert_called_once_with(points)
    assert field_class.return_value.evaluate.return_value == result
