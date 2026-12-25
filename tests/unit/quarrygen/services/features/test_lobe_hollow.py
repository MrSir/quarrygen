import numpy as np

from quarrygen.services.features.lobe_hollow import LobeHollowFeature
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.geometry.mask_distance import MaskDistance
from quarrygen.services.layout.quarry_layout import LobeHollow
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.features import FEATURE_FLOOR_HEIGHT, FEATURE_GRID_SHAPE, LOBE_DIPS, LOBE_RADII, LOBE_TEST
from tests.constants.layout import FLOAT_TOLERANCE

HOLLOW = LobeHollow(*LOBE_TEST)


def feature() -> LobeHollowFeature:
    return LobeHollowFeature(HOLLOW, GridWindows(FEATURE_GRID_SHAPE))


def floor() -> FloatArray:
    return np.full(FEATURE_GRID_SHAPE, FEATURE_FLOOR_HEIGHT)


def radii() -> FloatArray:
    rows, columns = FEATURE_GRID_SHAPE
    points = vertex_grid(columns - 1.0, rows - 1.0, 1.0)
    return np.asarray(np.linalg.norm(points - np.asarray(HOLLOW.centre), axis=-1), dtype=np.float64)


def masks() -> dict[str, BoolArray]:
    return {area.name: area.mask for area in feature().apply(floor()).areas}


def test_dip_is_the_depth_at_the_centre_and_falls_to_zero_at_the_radius() -> None:
    np.testing.assert_allclose(LOBE_DIPS, feature().dip(np.asarray(LOBE_RADII)), atol=FLOAT_TOLERANCE)


def test_apply_lowest_point_is_below_the_floor_by_the_depth() -> None:
    result = feature().apply(floor())

    assert FEATURE_FLOOR_HEIGHT - HOLLOW.depth == float(np.min(result.heights))
    assert bool(np.min(result.heights) < FEATURE_FLOOR_HEIGHT) is True


def test_apply_lowers_the_heights_by_the_dip() -> None:
    result = feature().apply(floor())

    np.testing.assert_allclose(floor() - feature().dip(radii()), result.heights, atol=FLOAT_TOLERANCE)


def test_apply_leaves_the_ground_outside_the_radius_unchanged() -> None:
    result = feature().apply(floor())

    np.testing.assert_allclose(FEATURE_FLOOR_HEIGHT, result.heights[radii() >= HOLLOW.radius], atol=FLOAT_TOLERANCE)


def test_apply_returns_the_water_and_the_mud_areas_with_their_surfaces() -> None:
    areas = feature().apply(floor()).areas

    assert [("lobe_hollow_water", HOLLOW.water_surface), ("lobe_hollow_mud", HOLLOW.mud_surface)] == [
        (area.name, area.surface) for area in areas
    ]


def test_apply_water_area_is_the_disc_within_the_water_radius() -> None:
    np.testing.assert_array_equal(radii() <= HOLLOW.water_radius, masks()["lobe_hollow_water"])


def test_apply_mud_area_is_the_ring_out_to_the_mud_width() -> None:
    expected = (radii() > HOLLOW.water_radius) & (radii() <= HOLLOW.water_radius + HOLLOW.mud_width)

    np.testing.assert_array_equal(expected, masks()["lobe_hollow_mud"])


def test_apply_mud_ring_surrounds_the_water() -> None:
    found = masks()
    water = found["lobe_hollow_water"]

    touching = MaskDistance().evaluate(water, 1.0) <= 1.0

    assert bool(np.all(found["lobe_hollow_mud"][touching & ~water])) is True
    assert bool(np.any(found["lobe_hollow_mud"] & water)) is False


def test_apply_leaves_the_given_heights_unchanged() -> None:
    heights = floor()

    feature().apply(heights)

    np.testing.assert_allclose(floor(), heights)
