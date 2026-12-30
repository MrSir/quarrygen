from pathlib import Path

import numpy as np
import pytest

from quarrygen.constants import ANCHOR_START_SUFFIX, ANCHOR_TOP_GATE_SUFFIX, UPPER_FACE_INDEX
from quarrygen.services.anchors.anchor import Anchor, AnchorPlacer
from quarrygen.services.build.build_file import load_build, to_json
from quarrygen.services.build.quarry_build import QuarryBuild, TerrainResult, build
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry, LaneSection
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import quarry_heights
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.mask_distance import MaskDistance
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.layout.quarry_layout import AnchorLeg, Anchors, Forest, QuarryLayout
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import RoadNetwork
from tests.boulder_support import Ditch, PlacedBoulders, boulder_fill, small_garden, wheel_gaps, with_rock_garden
from tests.constants.boulders import WHEEL_CHECK_PROBED
from tests.constants.build import (
    BUILD_ANCHOR_NAMES,
    BUILD_FULL_GRID_POINTS,
    BUILD_HEIGHT_TOLERANCE,
    BUILD_OUTPUT_FILE,
    BUILD_RIM_TOLERANCE,
    BUILD_TRAIL_CORNER_TOLERANCE,
    BUILD_TRAIL_GRADE_TOLERANCE,
)
from tests.constants.features import FEATURE_GRADIENT_TOLERANCE, ROCK_GARDEN_PIT_CENTRE
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.roads import JUNCTION_DISTANCE_TOLERANCE


def section_steps(sampler: GridSampler, lane: ClimbLaneGeometry, section: LaneSection) -> FloatArray:
    stations = np.arange(section.top + 1.0, section.foot - 1.0, 1.0)
    return np.asarray(-np.diff(sampler.sample(lane.line.points(stations))), dtype=np.float64)


def anchors_by_name(quarry_build: QuarryBuild) -> dict[str, Anchor]:
    return {anchor.name: anchor for anchor in quarry_build.anchors}


def layout_anchors(layout: QuarryLayout) -> Anchors:
    assert layout.anchors is not None
    return layout.anchors


def layout_forest(layout: QuarryLayout) -> Forest:
    assert layout.forest is not None
    return layout.forest


def area_masks(featured: FeatureResult) -> dict[str, BoolArray]:
    return {area.name: area.mask for area in featured.areas}


@pytest.mark.parametrize("name", ["main_climb", "short_climb"])
def test_build_climb_rises_at_its_grade_along_its_line_across_every_face(
    name: str, build_lanes: dict[str, ClimbLaneGeometry], build_sampler: GridSampler
) -> None:
    lane = build_lanes[name]

    steps = np.concatenate([section_steps(build_sampler, lane, section) for section in lane.sections])

    assert lane.lane.grade == pytest.approx(float(np.min(steps)), abs=FEATURE_GRADIENT_TOLERANCE)
    assert lane.lane.grade == pytest.approx(float(np.max(steps)), abs=FEATURE_GRADIENT_TOLERANCE)


def test_build_main_climb_runs_from_the_floor_to_the_rim(
    quarry_build: QuarryBuild, build_lanes: dict[str, ClimbLaneGeometry], build_terrain: PitHeightField
) -> None:
    lane = build_lanes["main_climb"]
    anchors = anchors_by_name(quarry_build)

    assert [UPPER_FACE_INDEX, UPPER_FACE_INDEX + 1] == [face.face for face in lane.lane.faces]
    assert build_terrain.floor_height == pytest.approx(anchors["main_climb_start"].z, abs=BUILD_HEIGHT_TOLERANCE)
    assert lane.sections[0].top_height == pytest.approx(anchors["main_climb_top_gate"].z, abs=BUILD_RIM_TOLERANCE)


def test_build_short_climb_reaches_the_shelf_and_not_the_rim(
    quarry_build: QuarryBuild, build_terrain: PitHeightField
) -> None:
    anchors = anchors_by_name(quarry_build)
    rim = anchors["main_climb_top_gate"].z

    top = anchors["short_climb" + ANCHOR_TOP_GATE_SUFFIX].z

    assert build_terrain.face_bottom(UPPER_FACE_INDEX) == pytest.approx(top, abs=BUILD_RIM_TOLERANCE)
    assert top < rim - build_terrain.face_bottom(UPPER_FACE_INDEX) / 2.0


def test_build_surface_grid_names_come_from_the_layout_surface_list(
    quarry_build: QuarryBuild, build_layout: QuarryLayout
) -> None:
    assert build_layout.surfaces is not None
    assert build_layout.surfaces.names == quarry_build.surfaces.names
    assert int(np.max(quarry_build.surfaces.indices)) < len(quarry_build.surfaces.names)
    assert quarry_build.heights.shape == quarry_build.surfaces.indices.shape


def test_build_surface_grid_uses_every_zone_surface(quarry_build: QuarryBuild, build_layout: QuarryLayout) -> None:
    assert build_layout.surfaces is not None
    zones = build_layout.surfaces.zones

    used = set(np.unique(quarry_build.surfaces.name_grid()).tolist())

    assert {zones.outside, zones.face, zones.shelf, zones.floor} <= used


def test_build_road_and_ramp_surfaces_win_over_the_zone_defaults(
    quarry_build: QuarryBuild, build_road_areas: tuple[SurfaceArea, ...]
) -> None:
    names = quarry_build.surfaces.name_grid()
    later = np.zeros(names.shape, dtype=np.bool_)
    wrong = {}

    for road in reversed(build_road_areas):
        wrong[road.name] = int(np.sum(names[road.mask & ~later] != road.surface))
        later |= road.mask

    assert dict.fromkeys(wrong, 0) == wrong


def test_build_climb_lane_surfaces_win_over_the_zones_but_not_over_roads_or_berms(
    quarry_build: QuarryBuild,
    build_featured: FeatureResult,
    build_road_mask: BoolArray,
    build_lanes: dict[str, ClimbLaneGeometry],
) -> None:
    masks = area_masks(build_featured)
    names = quarry_build.surfaces.name_grid()
    later = masks["safety_berm"] | masks["outer_berm"] | build_road_mask

    found = {name: set(np.unique(names[masks[name] & ~later]).tolist()) for name in build_lanes}

    assert {name: {lane.lane.surface} for name, lane in build_lanes.items()} == found


def test_build_forest_mask_is_zero_on_roads_berms_and_the_pit(
    quarry_build: QuarryBuild,
    build_featured: FeatureResult,
    build_road_mask: BoolArray,
    build_signed_distances: FloatArray,
) -> None:
    masks = area_masks(build_featured)
    berms = masks["safety_berm"] | masks["outer_berm"]

    assert [0, 0, 0] == [
        int(np.max(quarry_build.forest_mask[build_road_mask])),
        int(np.max(quarry_build.forest_mask[berms])),
        int(np.max(quarry_build.forest_mask[build_signed_distances < 0.0])),
    ]


def test_build_forest_mask_keeps_a_clearance_round_every_road(
    quarry_build: QuarryBuild, build_road_mask: BoolArray, build_layout: QuarryLayout
) -> None:
    clearance = layout_forest(build_layout).road_clearance

    near = np.isfinite(MaskDistance().evaluate(build_road_mask, clearance))

    assert 0 == int(np.max(quarry_build.forest_mask[near]))


def test_build_forest_mask_is_zero_along_the_trail(quarry_build: QuarryBuild, build_layout: QuarryLayout) -> None:
    trail = layout_forest(build_layout).trail
    points = np.argwhere(np.ones(quarry_build.heights.shape, dtype=np.bool_))[:, ::-1].astype(np.float64)
    distances = PolylineDistance(quarry_build.trail[:, :2]).project(points, trail.width).distances

    on_trail = points[distances <= trail.width / 2.0].astype(np.intp)

    assert 0 == int(np.max(quarry_build.forest_mask[on_trail[:, 1], on_trail[:, 0]]))


def test_build_forest_mask_plants_the_belt_round_the_pit(quarry_build: QuarryBuild) -> None:
    assert {0, 1} == set(np.unique(quarry_build.forest_mask).tolist())


def test_build_forest_mask_plants_only_within_the_band_of_the_rim_road_the_trail_and_the_entrance_road(
    quarry_build: QuarryBuild, build_layout: QuarryLayout, build_network: RoadNetwork
) -> None:
    forest = layout_forest(build_layout)
    paths = (
        (quarry_build.trail[:, :2], forest.trail.width),
        (build_network.rim_road.centreline, build_network.rim_road.width),
        (build_network.entrance_road.centreline, build_network.entrance_road.width),
    )
    planted = np.argwhere(quarry_build.forest_mask == 1)[:, ::-1].astype(np.float64) * quarry_build.spacing
    reached = np.zeros(len(planted), dtype=np.bool_)
    for polyline, width in paths:
        reach = width / 2.0 + forest.band_width
        reached |= PolylineDistance(polyline).project(planted, reach).distances <= reach

    assert (True, True) == (len(planted) > 0, bool(np.all(reached)))


def test_build_forest_mask_leaves_the_land_beyond_the_band_of_the_roads_and_the_trail_bare(
    quarry_build: QuarryBuild, build_layout: QuarryLayout, build_network: RoadNetwork
) -> None:
    forest = layout_forest(build_layout)
    belt = np.argwhere(quarry_build.forest_mask == 0)[:, ::-1].astype(np.float64) * quarry_build.spacing
    reach = max(build_network.rim_road.width, build_network.entrance_road.width, forest.trail.width) / 2.0
    reach += forest.band_width
    near_any = np.zeros(len(belt), dtype=np.bool_)
    for polyline in (
        quarry_build.trail[:, :2],
        build_network.rim_road.centreline,
        build_network.entrance_road.centreline,
    ):
        near_any |= PolylineDistance(polyline).project(belt, reach).distances <= reach

    far = belt[~near_any].astype(np.intp)

    assert 0 == int(np.max(quarry_build.forest_mask[far[:, 1], far[:, 0]]))


def test_build_carries_the_playable_bounds_of_the_layout(quarry_build: QuarryBuild, build_layout: QuarryLayout) -> None:
    assert build_layout.playable_bounds == quarry_build.playable_bounds


def test_build_trail_joins_the_rim_road_at_both_ends(quarry_build: QuarryBuild, build_network: RoadNetwork) -> None:
    ends = quarry_build.trail[[0, -1], :2]

    distances = PolylineDistance(build_network.rim_road.centreline).project(ends, np.inf).distances

    np.testing.assert_allclose([0.0, 0.0], distances, atol=JUNCTION_DISTANCE_TOLERANCE)


def test_build_trail_passes_each_layout_point(quarry_build: QuarryBuild, build_layout: QuarryLayout) -> None:
    points = np.array(layout_forest(build_layout).trail.points, dtype=np.float64)

    distances = PolylineDistance(quarry_build.trail[:, :2]).project(points, np.inf).distances

    assert float(np.max(distances)) <= BUILD_TRAIL_CORNER_TOLERANCE


def test_build_trail_is_never_steeper_than_its_grade_limit(
    quarry_build: QuarryBuild, build_layout: QuarryLayout
) -> None:
    steps = np.diff(quarry_build.trail, axis=0)

    grades = np.abs(steps[:, 2]) / np.linalg.norm(steps[:, :2], axis=1)

    assert float(np.max(grades)) <= layout_forest(build_layout).trail.max_grade + BUILD_TRAIL_GRADE_TOLERANCE


def test_build_surface_along_the_trail_is_the_trail_surface_off_the_roads(
    quarry_build: QuarryBuild, build_layout: QuarryLayout, build_road_mask: BoolArray
) -> None:
    cells = np.rint(quarry_build.trail[:, :2] / quarry_build.spacing).astype(np.intp)
    off_road = cells[~build_road_mask[cells[:, 1], cells[:, 0]]]

    found = set(quarry_build.surfaces.name_grid()[off_road[:, 1], off_road[:, 0]].tolist())

    assert len(off_road) > len(cells) // 2
    assert {layout_forest(build_layout).trail.surface} == found


def test_build_each_viewpoint_clearing_touches_the_rim(
    quarry_build: QuarryBuild, build_layout: QuarryLayout, build_terrain: PitHeightField
) -> None:
    anchors = anchors_by_name(quarry_build)
    points = np.array([[anchors[view.name].x, anchors[view.name].y] for view in layout_forest(build_layout).viewpoints])

    depths = build_terrain.edge_depths(points).face(UPPER_FACE_INDEX)

    np.testing.assert_allclose(np.zeros(len(points)), depths, atol=JUNCTION_DISTANCE_TOLERANCE)


def test_build_each_viewpoint_fence_runs_its_length_behind_the_rim(
    quarry_build: QuarryBuild, build_layout: QuarryLayout, build_terrain: PitHeightField
) -> None:
    viewpoints = layout_forest(build_layout).viewpoints

    lengths = [
        float(np.sum(np.linalg.norm(np.diff(fence.points[:, :2], axis=0), axis=1))) for fence in quarry_build.fences
    ]
    depths = [build_terrain.edge_depths(fence.points[:, :2]).face(UPPER_FACE_INDEX) for fence in quarry_build.fences]

    assert [view.name for view in viewpoints] == [fence.name for fence in quarry_build.fences]
    assert [view.fence_length for view in viewpoints] == pytest.approx(lengths, abs=JUNCTION_DISTANCE_TOLERANCE)
    for view, found in zip(viewpoints, depths, strict=True):
        np.testing.assert_allclose(np.full(len(found), -view.fence_offset), found, atol=JUNCTION_DISTANCE_TOLERANCE)


def test_build_names_every_anchor_once(quarry_build: QuarryBuild) -> None:
    assert list(BUILD_ANCHOR_NAMES) == [anchor.name for anchor in quarry_build.anchors]


def test_build_anchors_lie_inside_the_map_at_the_grid_height(
    quarry_build: QuarryBuild, build_layout: QuarryLayout, build_sampler: GridSampler
) -> None:
    placed = quarry_build.anchors + quarry_build.benchmark_route
    points = np.array([[anchor.x, anchor.y] for anchor in placed])

    assert all(build_layout.map_size.contains((anchor.x, anchor.y)) for anchor in placed) is True
    np.testing.assert_allclose(build_sampler.sample(points), [anchor.z for anchor in placed], atol=FLOAT_TOLERANCE)


def test_build_area_starts_lie_on_ground_flatter_than_the_start_slope_limit(
    quarry_build: QuarryBuild, build_layout: QuarryLayout, build_lanes: dict[str, ClimbLaneGeometry]
) -> None:
    anchors = layout_anchors(build_layout)
    placer = AnchorPlacer(quarry_build.heights, quarry_build.spacing)
    names = [name + ANCHOR_START_SUFFIX for name in build_lanes] + [
        course.name + "_" + course.points[0].name for course in anchors.courses
    ]
    placed = anchors_by_name(quarry_build)

    slopes = {name: placer.slope(np.array([placed[name].x, placed[name].y])) for name in names}

    assert {} == {name: slope for name, slope in slopes.items() if slope > anchors.start_max_slope}


def test_build_benchmark_route_starts_at_the_entrance_and_ends_at_the_last_anchor(
    quarry_build: QuarryBuild, build_network: RoadNetwork, build_layout: QuarryLayout
) -> None:
    route = quarry_build.benchmark_route
    last_leg = layout_anchors(build_layout).benchmark_route.legs[-1]
    assert isinstance(last_leg, AnchorLeg)
    last = anchors_by_name(quarry_build)[last_leg.anchors[-1]]

    np.testing.assert_allclose(build_network.entrance_road.centreline[0], [route[0].x, route[0].y])
    np.testing.assert_allclose([last.x, last.y], [route[-1].x, route[-1].y])
    assert [f"benchmark_route_{index:03d}" for index in range(len(route))] == [anchor.name for anchor in route]


def test_build_lifts_the_trail_and_fences_to_the_grid(quarry_build: QuarryBuild, build_sampler: GridSampler) -> None:
    lines = [quarry_build.trail, *(fence.points for fence in quarry_build.fences)]

    for line in lines:
        np.testing.assert_allclose(build_sampler.sample(line[:, :2]), line[:, 2], atol=FLOAT_TOLERANCE)


def test_quarry_heights_are_the_featured_heights_of_the_build_terrain(
    build_layout: QuarryLayout, build_featured: FeatureResult
) -> None:
    result = quarry_heights(build_layout)

    np.testing.assert_array_equal(build_featured.heights, result.heights)
    assert [area.name for area in build_featured.areas] == [area.name for area in result.areas]
    for expected, actual in zip(build_featured.areas, result.areas, strict=True):
        np.testing.assert_array_equal(expected.mask, actual.mask)


def test_build_to_json_then_load_build_gives_back_the_same_build(quarry_build: QuarryBuild, tmp_path: Path) -> None:
    path = tmp_path / BUILD_OUTPUT_FILE

    to_json(quarry_build, path)
    result = load_build(path)

    np.testing.assert_array_equal(quarry_build.heights, result.heights)
    np.testing.assert_array_equal(quarry_build.surfaces.indices, result.surfaces.indices)
    np.testing.assert_array_equal(quarry_build.forest_mask, result.forest_mask)
    np.testing.assert_array_equal(quarry_build.trail, result.trail)
    assert (
        quarry_build.surfaces.names,
        quarry_build.anchors,
        quarry_build.benchmark_route,
        quarry_build.playable_bounds,
    ) == (result.surfaces.names, result.anchors, result.benchmark_route, result.playable_bounds)


def test_build_fills_the_rock_garden_beside_the_other_rocks(
    build_layout: QuarryLayout, quarry_build: QuarryBuild, tmp_path: Path
) -> None:
    garden = small_garden(centre=ROCK_GARDEN_PIT_CENTRE, boulders=boulder_fill())
    path = tmp_path / BUILD_OUTPUT_FILE

    result = build(with_rock_garden(build_layout, garden))
    to_json(result, path)

    level = float(quarry_build.heights[int(garden.centre[1]), int(garden.centre[0])])
    ditch = Ditch(garden, result.heights, level)
    boulders = PlacedBoulders(result.rock_garden_rocks, boulder_fill())
    assert () == quarry_build.rock_garden_rocks
    assert quarry_build.rocks == result.rocks
    assert float(np.min(ditch.insets(boulders.points))) > 0.0
    assert 0 == wheel_gaps(ditch, boulders, WHEEL_CHECK_PROBED)
    assert result.rock_garden_rocks == load_build(path).rock_garden_rocks


def test_build_measures_the_outline_distance_of_the_full_grid_once(
    quarry_build: QuarryBuild, build_distance_point_counts: list[int]
) -> None:
    assert BUILD_FULL_GRID_POINTS == quarry_build.heights.size
    assert 1 == build_distance_point_counts.count(BUILD_FULL_GRID_POINTS)


def test_build_terrain_carries_the_outline_distance_of_every_grid_vertex(
    build_terrain_result: TerrainResult, build_signed_distances: FloatArray
) -> None:
    np.testing.assert_array_equal(build_signed_distances, build_terrain_result.outline_distances)
