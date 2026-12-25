import numpy as np
import pytest

from quarrygen.constants import (
    HEIGHT_GRID_SPACING,
    LOWER_FACE_INDEX,
    TERRACE_FACE_COORDINATES,
    TERRACE_SHELF_CENTRE_COORDINATE,
)
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import apply
from quarrygen.services.features.scree_collapse import FaceTopEdge
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.mask_distance import MaskDistance
from quarrygen.services.layout.quarry_layout import Features, QuarryLayout
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.road_paths import RoadPaths
from tests.constants.features import (
    BERM_PEAK_TOLERANCE,
    BIKE_LENGTH,
    FEATURE_AREA_NAMES,
    FEATURE_FLATNESS_TOLERANCE,
    FEATURE_GRADIENT_TOLERANCE,
    FEATURE_MIN_FACE_SLOPE,
    FEATURE_OUTER_SAMPLE_SHARE,
    FEATURE_RAY_LENGTH,
    FEATURE_RAY_STEP,
    FEATURE_RUN_LENGTH,
    FEATURE_SCREE_SIDE_ANGLES,
    FEATURE_SLOPE_TOLERANCE,
    FEATURE_STEP_LENGTH,
)
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.terrain import HEIGHT_TOLERANCE
from tests.feature_survey import BoundsEdgeProfiles, RayFace, SlopeRun

LOWER_FACE_SPAN = TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX]


def gradients(heights: FloatArray) -> FloatArray:
    rows, columns = np.gradient(heights, HEIGHT_GRID_SPACING)
    return np.asarray(np.hypot(rows, columns), dtype=np.float64)


def ray_face(featured: FeatureResult, terrain: PitHeightField, coordinates: FloatArray) -> RayFace:
    return RayFace(
        GridSampler(featured.heights),
        GridSampler(coordinates),
        terrain.pit_centre,
        FEATURE_RAY_STEP,
        FEATURE_STEP_LENGTH,
    )


def test_quarry_heights_returns_the_road_areas_then_the_feature_areas(featured: FeatureResult) -> None:
    names = [area.name for area in featured.areas]

    assert list(FEATURE_AREA_NAMES) == names[-len(FEATURE_AREA_NAMES) :]
    assert set(names[: -len(FEATURE_AREA_NAMES)]).isdisjoint(FEATURE_AREA_NAMES) is True


def test_quarry_heights_berm_peaks_at_its_height(
    change: FloatArray, area_masks: dict[str, BoolArray], layout_features: Features
) -> None:
    peak = float(np.max(change[area_masks["safety_berm"]]))

    assert layout_features.safety_berm.height == pytest.approx(peak, abs=BERM_PEAK_TOLERANCE)


def test_quarry_heights_berm_cross_section_is_no_steeper_than_the_rideable_slope(
    change: FloatArray,
    area_masks: dict[str, BoolArray],
    road_mask: BoolArray,
    layout_features: Features,
) -> None:
    berm = layout_features.safety_berm
    gap_reach = berm.gap_taper + berm.width
    gapped = MaskDistance().evaluate(road_mask | area_masks["scree_collapse"], gap_reach) <= gap_reach
    away_from_gaps = area_masks["safety_berm"] & ~gapped

    assert bool(np.max(gradients(change)[away_from_gaps]) <= berm.max_slope + FEATURE_GRADIENT_TOLERANCE) is True


def test_quarry_heights_berms_run_along_the_rim_and_the_shelf_lip(
    area_masks: dict[str, BoolArray], terrace_coordinates: FloatArray
) -> None:
    berm = area_masks["safety_berm"]

    assert [True, True] == [
        bool(np.any(berm & (terrace_coordinates < TERRACE_SHELF_CENTRE_COORDINATE - 1.0))),
        bool(np.any(berm & (terrace_coordinates > TERRACE_SHELF_CENTRE_COORDINATE))),
    ]


def test_quarry_heights_leaves_no_berm_on_any_road_footprint(
    area_masks: dict[str, BoolArray], road_masks: dict[str, BoolArray]
) -> None:
    berms = area_masks["safety_berm"] | area_masks["outer_berm"]

    assert {} == {name: int(np.sum(berms & mask)) for name, mask in road_masks.items() if np.any(berms & mask)}


def test_quarry_heights_features_leave_the_road_heights_unchanged(change: FloatArray, road_mask: BoolArray) -> None:
    assert float(np.max(np.abs(change[road_mask]))) <= HEIGHT_TOLERANCE


def test_quarry_heights_lobe_hollow_lowest_point_is_below_the_floor(
    featured: FeatureResult, area_masks: dict[str, BoolArray], features_terrain: PitHeightField
) -> None:
    assert bool(np.min(featured.heights[area_masks["lobe_hollow_water"]]) < features_terrain.floor_height) is True


def test_quarry_heights_lobe_hollow_has_a_mud_ring_round_the_water(area_masks: dict[str, BoolArray]) -> None:
    water = area_masks["lobe_hollow_water"]
    mud = area_masks["lobe_hollow_mud"]
    rim = (MaskDistance().evaluate(water, HEIGHT_GRID_SPACING) <= HEIGHT_GRID_SPACING) & ~water

    assert [True, False] == [bool(np.all(mud[rim])), bool(np.any(mud & water))]


def test_quarry_heights_scree_is_gentler_than_the_face_either_side(
    featured: FeatureResult,
    features_terrain: PitHeightField,
    terrace_coordinates: FloatArray,
    layout_features: Features,
) -> None:
    rays = ray_face(featured, features_terrain, terrace_coordinates)
    angle = layout_features.scree_collapse.angle_degrees
    sides = [rays.steepest(angle + offset, FEATURE_RAY_LENGTH, LOWER_FACE_SPAN) for offset in FEATURE_SCREE_SIDE_ANGLES]

    scree = rays.steepest(angle, FEATURE_RAY_LENGTH, LOWER_FACE_SPAN)

    assert [True, True] == [bool(scree < min(sides)), bool(min(sides) >= FEATURE_MIN_FACE_SLOPE)]


def test_quarry_heights_scree_surface_falls_at_its_slope(
    featured: FeatureResult, area_masks: dict[str, BoolArray], layout_features: Features
) -> None:
    median = float(np.median(gradients(featured.heights)[area_masks["scree_collapse"]]))

    assert layout_features.scree_collapse.slope == pytest.approx(median, abs=FEATURE_SLOPE_TOLERANCE)


def test_quarry_heights_scree_lies_on_the_lower_face(
    featured: FeatureResult,
    area_masks: dict[str, BoolArray],
    terrace_coordinates: FloatArray,
    features_terrain: PitHeightField,
) -> None:
    scree = area_masks["scree_collapse"]

    assert [True, True, True] == [
        bool(np.min(terrace_coordinates[scree]) >= LOWER_FACE_SPAN[0] - FLOAT_TOLERANCE),
        bool(np.max(featured.heights[scree]) <= features_terrain.shelf_height + FLOAT_TOLERANCE),
        bool(np.min(featured.heights[scree]) >= features_terrain.floor_height - FLOAT_TOLERANCE),
    ]


def test_quarry_heights_lip_berm_has_a_gap_over_the_scree(
    features_layout: QuarryLayout,
    features_terrain: PitHeightField,
    area_masks: dict[str, BoolArray],
    layout_features: Features,
) -> None:
    lines = NormalLines(sample_outline(features_layout.outline))
    scree = layout_features.scree_collapse
    berm = layout_features.safety_berm
    section = FaceTopEdge(
        features_terrain, features_terrain.pit_centre, lines, NormalLineSearch(lines), RoadPaths(lines)
    ).section(scree.angle_degrees, scree.face, scree.top_width)
    size = features_layout.map_size
    reach = berm.width / 2.0 + abs(berm.edge_offset(scree.face))

    over_scree = section.near(vertex_grid(size.width, size.depth, HEIGHT_GRID_SPACING), reach)

    assert [True, False] == [bool(np.any(over_scree)), bool(np.any(area_masks["safety_berm"] & over_scree))]


def test_quarry_heights_pick_up_heap_side_holds_its_slope_for_a_bike_length(
    change: FloatArray, layout_features: Features
) -> None:
    heap = next(heap for heap in layout_features.spoil_heaps.heaps if heap.long_side is not None)
    assert heap.long_side is not None

    run = SlopeRun(GridSampler(change), FEATURE_RAY_STEP).longest(
        np.asarray(heap.centre),
        heap.long_side.angle_degrees,
        FEATURE_RUN_LENGTH,
        heap.long_side.slope,
        FEATURE_SLOPE_TOLERANCE,
    )

    assert run >= BIKE_LENGTH


def test_quarry_heights_heaps_rise_to_their_heights(change: FloatArray, layout_features: Features) -> None:
    centres = np.array([heap.centre for heap in layout_features.spoil_heaps.heaps])

    np.testing.assert_allclose(
        [heap.height for heap in layout_features.spoil_heaps.heaps],
        GridSampler(change).sample(centres),
        atol=FLOAT_TOLERANCE,
    )


def test_quarry_heights_start_pad_is_flat(featured: FeatureResult, area_masks: dict[str, BoolArray]) -> None:
    assert float(np.ptp(featured.heights[area_masks["start_pad"]])) <= FEATURE_FLATNESS_TOLERANCE


def bounds_profiles(change: FloatArray, features_layout: QuarryLayout) -> BoundsEdgeProfiles:
    assert features_layout.playable_bounds is not None
    return BoundsEdgeProfiles(change, features_layout.playable_bounds, HEIGHT_GRID_SPACING, FEATURE_OUTER_SAMPLE_SHARE)


def test_quarry_heights_outer_berm_crests_on_all_four_bounds_edges(
    change: FloatArray, features_layout: QuarryLayout, layout_features: Features
) -> None:
    berm = layout_features.outer_berm
    profiles = bounds_profiles(change, features_layout).outward(int(berm.width) + 1)

    np.testing.assert_allclose(
        np.full(4, berm.slope * (berm.width - berm.curve_length / 2.0)), profiles[:, 0], atol=FLOAT_TOLERANCE
    )


def test_quarry_heights_outer_berm_profile_follows_its_curve_and_slope_away_from_the_bounds(
    change: FloatArray, features_layout: QuarryLayout, layout_features: Features
) -> None:
    berm = layout_features.outer_berm
    profiles = bounds_profiles(change, features_layout).outward(int(berm.width) + 1)
    curve_start = int(berm.width - berm.curve_length)

    steps = -np.diff(profiles, axis=1) / HEIGHT_GRID_SPACING

    assert [True, True, True] == [
        bool(np.max(steps) <= berm.slope + FLOAT_TOLERANCE),
        bool(np.allclose(steps[:, :curve_start], berm.slope)),
        bool(np.allclose(profiles[:, -1], 0.0, atol=FLOAT_TOLERANCE)),
    ]


def test_quarry_heights_outer_berm_is_the_same_on_both_sides_of_the_bounds(
    change: FloatArray, features_layout: QuarryLayout, layout_features: Features
) -> None:
    length = int(layout_features.outer_berm.width) + 1
    profiles = bounds_profiles(change, features_layout)

    np.testing.assert_allclose(profiles.outward(length), profiles.inward(length), atol=FLOAT_TOLERANCE)


def test_quarry_heights_outer_berm_leaves_the_map_edge_flat(change: FloatArray) -> None:
    edges = np.concatenate([change[0], change[-1], change[:, 0], change[:, -1]])

    np.testing.assert_allclose(0.0, edges, atol=FLOAT_TOLERANCE)


def test_apply_on_the_carved_heights_lays_out_the_roads_and_gives_the_quarry_heights(
    features_layout: QuarryLayout, carved: FloatArray, featured: FeatureResult
) -> None:
    result = apply(carved, features_layout)

    np.testing.assert_allclose(featured.heights, result.heights, atol=FLOAT_TOLERANCE)
    assert list(FEATURE_AREA_NAMES) == [area.name for area in result.areas]
