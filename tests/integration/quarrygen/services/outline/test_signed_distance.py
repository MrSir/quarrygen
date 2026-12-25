import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.outline.signed_distance import signed_distance
from tests.constants.layout import (
    CIRCLE_CENTRE,
    CIRCLE_OUTSIDE_OFFSET,
    CIRCLE_RADIUS,
    CIRCLE_SAMPLING_TOLERANCE,
    FLOAT_TOLERANCE,
    GRID_MARGIN,
    GRID_STEP,
    RANDOM_POINT_COUNT,
    RANDOM_SEED,
)
from tests.signed_distance_reference import BruteForceSignedDistance


def map_grid(layout: QuarryLayout) -> FloatArray:
    xs = np.arange(0.0, layout.map_size.width + GRID_STEP, GRID_STEP)
    ys = np.arange(0.0, layout.map_size.depth + GRID_STEP, GRID_STEP)
    return np.stack(np.meshgrid(xs, ys), axis=-1)


def test_signed_distance_of_the_circle_fixture(circle_layout: QuarryLayout) -> None:
    points = np.array(
        [
            CIRCLE_CENTRE,
            (CIRCLE_CENTRE[0] - CIRCLE_RADIUS, CIRCLE_CENTRE[1]),
            (CIRCLE_CENTRE[0] + CIRCLE_RADIUS + CIRCLE_OUTSIDE_OFFSET, CIRCLE_CENTRE[1]),
        ],
    )

    np.testing.assert_allclose(
        [-CIRCLE_RADIUS, 0.0, CIRCLE_OUTSIDE_OFFSET],
        signed_distance(points, sample_outline(circle_layout.outline)),
        atol=CIRCLE_SAMPLING_TOLERANCE,
    )


def test_signed_distance_of_the_circle_fixture_on_a_grid(circle_layout: QuarryLayout) -> None:
    grid = map_grid(circle_layout)
    expected = np.linalg.norm(grid - np.asarray(CIRCLE_CENTRE), axis=-1) - CIRCLE_RADIUS

    np.testing.assert_allclose(
        expected,
        signed_distance(grid, sample_outline(circle_layout.outline)),
        atol=CIRCLE_SAMPLING_TOLERANCE,
    )


def test_signed_distance_matches_brute_force(rounded_rectangle_layout: QuarryLayout) -> None:
    polyline = sample_outline(rounded_rectangle_layout.outline)
    lower = polyline.min(axis=0) - GRID_MARGIN
    upper = polyline.max(axis=0) + GRID_MARGIN
    points = np.random.default_rng(RANDOM_SEED).uniform(lower, upper, size=(RANDOM_POINT_COUNT // 4, 2))

    np.testing.assert_allclose(
        BruteForceSignedDistance(polyline).evaluate(points),
        signed_distance(points, polyline),
        atol=FLOAT_TOLERANCE,
    )


@pytest.mark.parametrize("layout_fixture", ["circle_layout", "rounded_rectangle_layout"])
def test_signed_distance_grid_matches_point_by_point(layout_fixture: str, request: pytest.FixtureRequest) -> None:
    layout: QuarryLayout = request.getfixturevalue(layout_fixture)
    polyline = sample_outline(layout.outline)
    grid = map_grid(layout)[::8, ::8]

    pointwise = np.array([[signed_distance(point, polyline) for point in row] for row in grid])

    np.testing.assert_allclose(pointwise, signed_distance(grid, polyline), atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("layout_fixture", ["circle_layout", "rounded_rectangle_layout"])
def test_signed_distance_is_zero_on_the_polyline(layout_fixture: str, request: pytest.FixtureRequest) -> None:
    layout: QuarryLayout = request.getfixturevalue(layout_fixture)
    polyline = sample_outline(layout.outline)

    np.testing.assert_allclose(np.zeros(len(polyline)), signed_distance(polyline, polyline), atol=FLOAT_TOLERANCE)
