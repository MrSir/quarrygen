import numpy as np

from quarrygen.services.features.outer_berm import OuterBermFeature
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import MapSize, OuterBerm
from tests.constants import (
    FEATURE_FLOOR_HEIGHT,
    FLOAT_TOLERANCE,
    OUTER_CLIMBS,
    OUTER_EDGE_DISTANCES,
    OUTER_EDGE_POINTS,
    OUTER_MAP_SIZE,
    OUTER_RISES,
    OUTER_SLOPE_TOLERANCE,
    OUTER_TEST,
)

BERM = OuterBerm(*OUTER_TEST)
MAP_SIZE = MapSize(*OUTER_MAP_SIZE)
FULL_RISE = BERM.slope * (BERM.width - BERM.curve_length / 2.0)


def grid() -> FloatArray:
    return vertex_grid(MAP_SIZE.width, MAP_SIZE.depth, 1.0)


def feature(gaps: FloatArray | None = None) -> OuterBermFeature:
    points = grid()
    return OuterBermFeature(BERM, MAP_SIZE, points, np.ones(points.shape[:-1]) if gaps is None else gaps)


def ground() -> FloatArray:
    return np.full(grid().shape[:-1], FEATURE_FLOOR_HEIGHT)


def test_edge_distances_are_the_distance_to_the_nearest_map_edge() -> None:
    points = np.asarray(OUTER_EDGE_POINTS)

    result = OuterBermFeature(BERM, MAP_SIZE, points, np.ones(len(points))).edge_distances()

    np.testing.assert_allclose(OUTER_EDGE_DISTANCES, result)


def test_rise_curves_up_over_the_curve_length_then_climbs_at_the_slope() -> None:
    np.testing.assert_allclose(OUTER_RISES, feature().rise(np.asarray(OUTER_CLIMBS)), atol=FLOAT_TOLERANCE)


def test_rise_gradient_reaches_the_slope_and_never_passes_it() -> None:
    climbs = np.linspace(0.0, BERM.width, 2001)

    gradients = np.diff(feature().rise(climbs)) / np.diff(climbs)

    assert bool(np.max(gradients) <= BERM.slope + OUTER_SLOPE_TOLERANCE) is True
    np.testing.assert_allclose(BERM.slope, gradients[climbs[1:] > BERM.curve_length + 1.0])


def test_apply_raises_the_berm_on_all_four_map_edges() -> None:
    heights = feature().apply(ground()).heights
    middle_row = heights.shape[0] // 2
    middle_column = heights.shape[1] // 2

    np.testing.assert_allclose(
        [FEATURE_FLOOR_HEIGHT + FULL_RISE] * 4,
        [heights[0, middle_column], heights[-1, middle_column], heights[middle_row, 0], heights[middle_row, -1]],
        atol=FLOAT_TOLERANCE,
    )


def test_apply_profile_into_the_map_follows_the_rise() -> None:
    heights = feature().apply(ground()).heights
    middle_row = heights.shape[0] // 2
    inset = np.arange(BERM.width + 1.0)

    np.testing.assert_allclose(
        FEATURE_FLOOR_HEIGHT + feature().rise(BERM.width - inset),
        heights[middle_row, : len(inset)],
        atol=FLOAT_TOLERANCE,
    )


def test_apply_leaves_the_ground_inside_the_berm_unchanged() -> None:
    result = feature().apply(ground())
    inside = feature().edge_distances() >= BERM.width

    np.testing.assert_allclose(FEATURE_FLOOR_HEIGHT, result.heights[inside], atol=FLOAT_TOLERANCE)


def test_apply_leaves_no_berm_where_the_gap_factor_is_zero() -> None:
    gaps = np.ones(ground().shape)
    gaps[:, : int(MAP_SIZE.width) // 2] = 0.0

    result = feature(gaps).apply(ground())

    np.testing.assert_allclose(FEATURE_FLOOR_HEIGHT, result.heights[gaps == 0.0], atol=FLOAT_TOLERANCE)
    assert bool(np.any(result.areas[0].mask[gaps == 0.0])) is False


def test_apply_returns_the_berm_band_as_its_area() -> None:
    result = feature().apply(ground())

    assert [("outer_berm", BERM.surface)] == [(area.name, area.surface) for area in result.areas]
    np.testing.assert_array_equal(feature().edge_distances() < BERM.width, result.areas[0].mask)
