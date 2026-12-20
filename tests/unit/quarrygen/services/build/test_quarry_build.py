import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.build.quarry_build import QuarryBuilder, TerrainResult, build
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Anchors,
    Climbs,
    Features,
    Forest,
    PlayableBounds,
    QuarryLayout,
    Roads,
    Surfaces,
    Terrace,
)
from quarrygen.services.roads.road_footprint import SurfaceArea
from tests.constants import COARSE_HEIGHT_SPACING, ROAD_SURFACES

QUARRY_BUILD = "quarrygen.services.build.quarry_build"
SHAPE = (3, 4)


@pytest.fixture
def build_layout(
    quarry_layout: QuarryLayout,
    terrace: Terrace,
    roads: Roads,
    features: Features,
    climbs: Climbs,
    surfaces: Surfaces,
    forest: Forest,
    anchors: Anchors,
    playable_bounds: PlayableBounds,
) -> QuarryLayout:
    return dataclasses.replace(
        quarry_layout,
        terrace=terrace,
        roads=roads,
        features=features,
        climbs=climbs,
        surfaces=surfaces,
        forest=forest,
        anchors=anchors,
        playable_bounds=playable_bounds,
    )


def area(name: str, cell: tuple[int, int] | None = None) -> SurfaceArea:
    mask = np.zeros(SHAPE, dtype=np.bool_)
    if cell is not None:
        mask[cell] = True
    return SurfaceArea(name, ROAD_SURFACES[0], mask)


def quarry_builder(layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> tuple[QuarryBuilder, dict[str, Any]]:
    parts = {"terrain": mocker.MagicMock(), "top_edge": mocker.MagicMock()}
    return QuarryBuilder(layout, parts["terrain"], parts["top_edge"], COARSE_HEIGHT_SPACING), parts


def terrain_result(mocker: pytest_mock.MockerFixture, areas: tuple[SurfaceArea, ...] = ()) -> TerrainResult:
    return TerrainResult(
        mocker.MagicMock(),
        (area("rim_road", (0, 0)),),
        (mocker.MagicMock(),),
        FeatureResult(np.zeros(SHAPE), areas),
    )


def anchor(name: str) -> Anchor:
    return Anchor(name, 0.0, 0.0, 0.0, 0.0)


def anchor_classes(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    patched = {
        name: mocker.patch(f"{QUARRY_BUILD}.{name}")
        for name in (
            "ClimbAnchors",
            "CourseAnchors",
            "PickUpAnchors",
            "EntranceAnchorBuilder",
            "ViewpointAnchors",
            "StartSlopeCheck",
        )
    }
    patched["ClimbAnchors"].return_value.build.return_value = (
        anchor("main_climb_start"),
        anchor("main_climb_top_gate"),
    )
    patched["CourseAnchors"].return_value.build.return_value = (anchor("balance_start"), anchor("balance_lane_end"))
    patched["PickUpAnchors"].return_value.build.return_value = (anchor("pick_up_start"),)
    patched["EntranceAnchorBuilder"].return_value.build.return_value = (anchor("boom_gate"),)
    patched["ViewpointAnchors"].return_value.build.side_effect = lambda viewpoint: anchor(viewpoint)
    patched["ViewpointAnchors"].return_value.sign.side_effect = lambda viewpoint: anchor(f"{viewpoint}_sign")
    return patched


def test_terrain_carves_the_roads_then_applies_the_features_with_the_climb_lanes(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{QUARRY_BUILD}.{name}")
        for name in ("road_network", "heights_with_roads", "road_areas", "climb_lanes", "feature_set")
    }
    carved = patched["heights_with_roads"].return_value
    builder, _ = quarry_builder(build_layout, mocker)

    result = builder.terrain()

    patched["road_network"].assert_called_once_with(build_layout)
    patched["heights_with_roads"].assert_called_once_with(
        build_layout, COARSE_HEIGHT_SPACING, patched["road_network"].return_value
    )
    patched["road_areas"].assert_called_once_with(
        patched["road_network"].return_value, carved.shape, COARSE_HEIGHT_SPACING
    )
    patched["climb_lanes"].assert_called_once_with(build_layout)
    patched["feature_set"].assert_called_once_with(
        build_layout,
        patched["road_areas"].return_value,
        carved.shape,
        COARSE_HEIGHT_SPACING,
        patched["climb_lanes"].return_value,
    )
    patched["feature_set"].return_value.apply.assert_called_once_with(carved)
    assert (
        patched["road_network"].return_value,
        patched["road_areas"].return_value,
        patched["climb_lanes"].return_value,
        patched["feature_set"].return_value.apply.return_value,
    ) == (result.network, result.roads, result.lanes, result.featured)


def test_forest_paths_build_the_trail_from_the_rim_road_and_the_viewpoints_on_the_top_edge(
    build_layout: QuarryLayout, forest: Forest, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{QUARRY_BUILD}.{name}")
        for name in (
            "ForestPathBuilder",
            "TrailBuilder",
            "ViewpointBuilder",
            "CurvedPaths",
            "RoadPaths",
            "NormalLines",
            "sample_outline",
        )
    }
    network = mocker.MagicMock()
    builder, parts = quarry_builder(build_layout, mocker)

    result = builder.forest_paths(network)

    patched["sample_outline"].assert_called_once_with(build_layout.outline)
    patched["NormalLines"].assert_called_once_with(patched["sample_outline"].return_value)
    patched["RoadPaths"].assert_called_once_with(patched["NormalLines"].return_value)
    patched["CurvedPaths"].assert_called_once_with(patched["RoadPaths"].return_value)
    patched["TrailBuilder"].assert_called_once_with(network.rim_road.centreline, patched["CurvedPaths"].return_value)
    patched["ViewpointBuilder"].assert_called_once_with(parts["top_edge"])
    patched["ForestPathBuilder"].assert_called_once_with(
        patched["TrailBuilder"].return_value, patched["ViewpointBuilder"].return_value
    )
    patched["ForestPathBuilder"].return_value.build.assert_called_once_with(forest)
    assert patched["ForestPathBuilder"].return_value.build.return_value == result


def test_forest_paths_need_a_forest_section(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    patched = mocker.patch(f"{QUARRY_BUILD}.ForestPathBuilder")
    builder, _ = quarry_builder(dataclasses.replace(build_layout, forest=None), mocker)

    with pytest.raises(LayoutFormatError) as error_info:
        builder.forest_paths(mocker.MagicMock())

    assert "layout.forest: missing" == str(error_info.value)
    patched.return_value.build.assert_not_called()


def test_forest_mask_plants_outside_the_rim_road_offset_and_clears_the_blocked_cells(
    build_layout: QuarryLayout, forest: Forest, roads: Roads, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{QUARRY_BUILD}.{name}")
        for name in ("ForestMask", "MaskDistance", "GridWindows", "SignedDistanceField", "sample_outline")
    }
    blocked = mocker.patch(f"{QUARRY_BUILD}.QuarryBuilder.blocked")
    grid = np.zeros((*SHAPE, 2))
    result_terrain = terrain_result(mocker)
    paths = mocker.MagicMock()
    builder, _ = quarry_builder(build_layout, mocker)

    result = builder.forest_mask(grid, result_terrain, paths)

    patched["MaskDistance"].assert_called_once_with(COARSE_HEIGHT_SPACING)
    patched["GridWindows"].assert_called_once_with(SHAPE, COARSE_HEIGHT_SPACING)
    patched["ForestMask"].assert_called_once_with(
        forest,
        roads.rim_road.offset,
        patched["MaskDistance"].return_value,
        patched["GridWindows"].return_value,
        (result_terrain.network.rim_road, result_terrain.network.entrance_road),
    )
    patched["sample_outline"].assert_called_once_with(build_layout.outline)
    patched["SignedDistanceField"].assert_called_once_with(patched["sample_outline"].return_value)
    patched["SignedDistanceField"].return_value.evaluate.assert_called_once_with(grid)
    blocked.assert_called_once_with(result_terrain)
    patched["ForestMask"].return_value.evaluate.assert_called_once_with(
        patched["SignedDistanceField"].return_value.evaluate.return_value, blocked.return_value, paths
    )
    assert patched["ForestMask"].return_value.evaluate.return_value == result


def test_forest_mask_needs_a_roads_section(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    patched = mocker.patch(f"{QUARRY_BUILD}.ForestMask")
    builder, _ = quarry_builder(dataclasses.replace(build_layout, roads=None), mocker)

    with pytest.raises(LayoutFormatError) as error_info:
        builder.forest_mask(np.zeros((*SHAPE, 2)), terrain_result(mocker), mocker.MagicMock())

    assert "layout.roads: missing" == str(error_info.value)
    patched.assert_not_called()


def test_build_needs_the_playable_bounds(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    for name in ("terrain", "forest_paths", "with_trail", "anchors", "forest_mask", "benchmark_route", "lifted"):
        mocker.patch(f"{QUARRY_BUILD}.QuarryBuilder.{name}")
    mocker.patch(f"{QUARRY_BUILD}.vertex_grid")
    mocker.patch(f"{QUARRY_BUILD}.surface_map")
    mocker.patch(f"{QUARRY_BUILD}.AnchorPlacer")
    mocker.patch(f"{QUARRY_BUILD}.GridSampler")
    builder, _ = quarry_builder(dataclasses.replace(build_layout, playable_bounds=None), mocker)

    with pytest.raises(LayoutFormatError) as error_info:
        builder.build()

    assert "layout.map.playable_bounds: missing" == str(error_info.value)


def test_blocked_is_every_road_and_both_berms_but_no_other_feature(mocker: pytest_mock.MockerFixture) -> None:
    result_terrain = terrain_result(
        mocker,
        (area("safety_berm", (1, 1)), area("outer_berm", (2, 3)), area("lobe_hollow_water", (2, 0))),
    )

    result = QuarryBuilder.blocked(result_terrain)

    np.testing.assert_array_equal(
        [[True, False, False, False], [False, True, False, False], [False, False, False, True]], result
    )


def test_with_trail_carves_the_trail_clear_of_the_road_and_berm_footprints(
    build_layout: QuarryLayout, forest: Forest, roads: Roads, mocker: pytest_mock.MockerFixture
) -> None:
    carver = mocker.patch(f"{QUARRY_BUILD}.TrailCarver")
    carved = carver.return_value.carve.return_value
    carved.heights = np.ones(SHAPE)
    result_terrain = terrain_result(mocker, (area("safety_berm", (1, 1)), area("start_pad", (2, 2))))
    paths = mocker.MagicMock()
    builder, _ = quarry_builder(build_layout, mocker)

    result = builder.with_trail(result_terrain, paths)

    carver.assert_called_once_with(forest, roads.crossfall, COARSE_HEIGHT_SPACING)
    heights, given_paths, given_roads, footprints, berms = carver.return_value.carve.call_args.args
    assert result_terrain.featured.heights is heights
    assert (paths, result_terrain.network.carve_order()) == (given_paths, given_roads)
    np.testing.assert_array_equal(result_terrain.roads[0].mask, footprints)
    np.testing.assert_array_equal(result_terrain.featured.areas[0].mask, berms)
    assert carved.heights is result.featured.heights
    assert (result_terrain.featured.areas, carved.areas) == (result.featured.areas, result.trails)


def test_footprints_of_no_areas_are_empty() -> None:
    np.testing.assert_array_equal(np.zeros(SHAPE, dtype=np.bool_), QuarryBuilder.footprints((), SHAPE))


def test_anchors_place_climbs_courses_pick_up_entrance_then_viewpoints(
    build_layout: QuarryLayout, features: Features, anchors: Anchors, mocker: pytest_mock.MockerFixture
) -> None:
    patched = anchor_classes(mocker)
    result_terrain = terrain_result(mocker)
    paths = mocker.MagicMock()
    paths.viewpoints = ("west", "north")
    placer = mocker.MagicMock()
    builder, parts = quarry_builder(build_layout, mocker)

    result = builder.anchors(result_terrain, paths, placer)

    patched["ClimbAnchors"].return_value.build.assert_called_once_with(result_terrain.lanes[0])
    patched["CourseAnchors"].return_value.build.assert_called_once_with(anchors.courses[0])
    patched["PickUpAnchors"].assert_called_once_with(placer, features.spoil_heaps.heaps)
    patched["PickUpAnchors"].return_value.build.assert_called_once_with(anchors.pick_up)
    patched["EntranceAnchorBuilder"].assert_called_once_with(placer, result_terrain.network.entrance_road)
    patched["EntranceAnchorBuilder"].return_value.build.assert_called_once_with(anchors.entrance)
    patched["ViewpointAnchors"].assert_called_with(placer, parts["terrain"].pit_centre)
    assert [
        "main_climb_start",
        "main_climb_top_gate",
        "balance_start",
        "balance_lane_end",
        "pick_up_start",
        "boom_gate",
        "west",
        "north",
        "west_sign",
        "north_sign",
    ] == [found.name for found in result]


def test_anchors_check_the_climb_and_course_starts_against_the_start_slope_limit(
    build_layout: QuarryLayout, anchors: Anchors, mocker: pytest_mock.MockerFixture
) -> None:
    patched = anchor_classes(mocker)
    result_terrain = terrain_result(mocker)
    lane: Any = result_terrain.lanes[0]
    lane.lane.name = "main_climb"
    placer = mocker.MagicMock()
    builder, _ = quarry_builder(build_layout, mocker)

    builder.anchors(result_terrain, mocker.MagicMock(), placer)

    patched["StartSlopeCheck"].assert_called_once_with(placer, anchors.start_max_slope)
    patched["StartSlopeCheck"].return_value.check.assert_called_once_with((
        anchor("main_climb_start"),
        anchor("balance_start"),
    ))


def test_anchors_need_an_anchors_section(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    patched = anchor_classes(mocker)
    builder, _ = quarry_builder(dataclasses.replace(build_layout, anchors=None), mocker)

    with pytest.raises(LayoutFormatError) as error_info:
        builder.anchors(terrain_result(mocker), mocker.MagicMock(), mocker.MagicMock())

    assert "layout.anchors: missing" == str(error_info.value)
    patched["ClimbAnchors"].return_value.build.assert_not_called()


def test_anchors_without_features_give_the_pick_up_no_heaps(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = anchor_classes(mocker)
    placer = mocker.MagicMock()
    builder, _ = quarry_builder(dataclasses.replace(build_layout, features=None), mocker)

    builder.anchors(terrain_result(mocker), mocker.MagicMock(), placer)

    patched["PickUpAnchors"].assert_called_once_with(placer, ())


def test_starts_keep_each_lane_start_and_each_course_first_point(
    anchors: Anchors, mocker: pytest_mock.MockerFixture
) -> None:
    lane = mocker.MagicMock()
    lane.lane.name = "short_climb"
    placed = tuple(
        anchor(name)
        for name in ("short_climb_start", "short_climb_top_gate", "balance_start", "balance_lane_start", "mud_start")
    )

    result = QuarryBuilder.starts((lane,), anchors, placed)

    assert (anchor("short_climb_start"), anchor("balance_start")) == result


def test_benchmark_route_follows_every_road_and_the_trail(
    build_layout: QuarryLayout, anchors: Anchors, mocker: pytest_mock.MockerFixture
) -> None:
    route_builder = mocker.patch(f"{QUARRY_BUILD}.BenchmarkRouteBuilder")
    roads = [mocker.MagicMock(), mocker.MagicMock()]
    for road, name, closed in zip(roads, ("rim_road", "entrance_road"), (True, False), strict=True):
        road.name = name
        road.centreline = np.array([[0.0, 0.0], [1.0, 0.0]])
        road.is_closed.return_value = closed
    network = mocker.MagicMock()
    network.carve_order.return_value = roads
    paths = mocker.MagicMock()
    placed = (anchor("balance_start"),)
    placer = mocker.MagicMock()
    builder, _ = quarry_builder(build_layout, mocker)

    result = builder.benchmark_route(network, paths, placed, placer)

    routes, given_anchors, given_placer = route_builder.call_args.args
    assert {"rim_road": True, "entrance_road": False, "trail": False} == {
        name: path.closed for name, path in routes.items()
    }
    assert paths.trail is routes["trail"].points
    assert (placed, placer) == (given_anchors, given_placer)
    route_builder.return_value.build.assert_called_once_with(anchors.benchmark_route)
    assert route_builder.return_value.build.return_value == result


def test_lifted_adds_the_grid_height_to_each_point() -> None:
    heights = np.array([[0.0, 1.0, 2.0], [10.0, 11.0, 12.0]])
    result = QuarryBuilder.lifted(GridSampler(heights), np.array([[0.5, 0.0], [1.0, 0.5]]))

    np.testing.assert_allclose([[0.5, 0.0, 0.5], [1.0, 0.5, 6.0]], result)


def test_build_puts_together_heights_surfaces_forest_anchors_route_trail_and_fences(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    result_terrain = terrain_result(mocker, (area("start_pad", (1, 2)),))
    methods = {
        name: mocker.patch(f"{QUARRY_BUILD}.QuarryBuilder.{name}")
        for name in ("terrain", "forest_paths", "with_trail", "anchors", "forest_mask", "benchmark_route", "lifted")
    }
    methods["terrain"].return_value = result_terrain
    trailed = dataclasses.replace(
        result_terrain,
        featured=FeatureResult(np.ones(SHAPE), result_terrain.featured.areas),
        trails=(area("trail", (2, 2)),),
    )
    methods["with_trail"].return_value = trailed
    viewpoint = mocker.MagicMock()
    viewpoint.viewpoint.name = "west_viewpoint"
    methods["forest_paths"].return_value.viewpoints = (viewpoint,)
    methods["lifted"].side_effect = lambda _, points: ("lifted", points)
    patched = {name: mocker.patch(f"{QUARRY_BUILD}.{name}") for name in ("vertex_grid", "surface_map", "AnchorPlacer")}
    builder, parts = quarry_builder(build_layout, mocker)

    result = builder.build()

    paths = methods["forest_paths"].return_value
    grid = patched["vertex_grid"].return_value
    patched["vertex_grid"].assert_called_once_with(
        build_layout.map_size.width, build_layout.map_size.depth, COARSE_HEIGHT_SPACING
    )
    methods["forest_paths"].assert_called_once_with(result_terrain.network)
    methods["with_trail"].assert_called_once_with(result_terrain, paths)
    patched["AnchorPlacer"].assert_called_once_with(trailed.featured.heights, COARSE_HEIGHT_SPACING)
    methods["anchors"].assert_called_once_with(trailed, paths, patched["AnchorPlacer"].return_value)
    parts["terrain"].terrace_coordinate.assert_called_once_with(grid)
    patched["surface_map"].assert_called_once_with(
        build_layout,
        parts["terrain"].terrace_coordinate.return_value,
        trailed.featured.areas + trailed.trails + trailed.roads,
    )
    methods["forest_mask"].assert_called_once_with(grid, trailed, paths)
    methods["benchmark_route"].assert_called_once_with(
        trailed.network, paths, methods["anchors"].return_value, patched["AnchorPlacer"].return_value
    )
    assert (
        COARSE_HEIGHT_SPACING,
        trailed.featured.heights,
        patched["surface_map"].return_value,
        methods["forest_mask"].return_value,
        build_layout.playable_bounds,
        methods["anchors"].return_value,
        methods["benchmark_route"].return_value,
        ("lifted", paths.trail),
    ) == (
        result.spacing,
        result.heights,
        result.surfaces,
        result.forest_mask,
        result.playable_bounds,
        result.anchors,
        result.benchmark_route,
        result.trail,
    )
    assert [("west_viewpoint", ("lifted", viewpoint.fence))] == [(fence.name, fence.points) for fence in result.fences]


@pytest.mark.parametrize(
    ("spacing", "expected_spacing"),
    [(None, HEIGHT_GRID_SPACING), (COARSE_HEIGHT_SPACING, COARSE_HEIGHT_SPACING)],
)
def test_build_wires_the_builder_on_the_pit_terrain_and_its_top_edge(
    spacing: float | None, expected_spacing: float, build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{QUARRY_BUILD}.{name}")
        for name in (
            "pit_height_field",
            "sample_outline",
            "NormalLines",
            "NormalLineSearch",
            "RoadPaths",
            "FaceTopEdge",
            "QuarryBuilder",
        )
    }
    terrain = patched["pit_height_field"].return_value
    lines = patched["NormalLines"].return_value

    result = build(build_layout) if spacing is None else build(build_layout, spacing)

    patched["pit_height_field"].assert_called_once_with(build_layout)
    patched["sample_outline"].assert_called_once_with(build_layout.outline)
    patched["NormalLines"].assert_called_once_with(patched["sample_outline"].return_value)
    patched["NormalLineSearch"].assert_called_once_with(lines)
    patched["RoadPaths"].assert_called_once_with(lines)
    patched["FaceTopEdge"].assert_called_once_with(
        terrain, terrain.pit_centre, lines, patched["NormalLineSearch"].return_value, patched["RoadPaths"].return_value
    )
    patched["QuarryBuilder"].assert_called_once_with(
        build_layout, terrain, patched["FaceTopEdge"].return_value, expected_spacing
    )
    assert patched["QuarryBuilder"].return_value.build.return_value == result


def test_cut_faces_are_empty_without_a_cut_faces_section(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    builder, _ = quarry_builder(build_layout, mocker)

    assert () == builder.cut_faces(terrain_result(mocker))
    assert () == builder.toe_walls(terrain_result(mocker))


def test_rocks_are_empty_without_a_rocks_section(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = quarry_builder(build_layout, mocker)
    quarry_rocks = mocker.patch(f"{QUARRY_BUILD}.QuarryRocks")

    assert () == builder.rocks(terrain_result(mocker), mocker.MagicMock(), ())
    quarry_rocks.assert_not_called()


def test_rocks_are_placed_on_the_featured_terrain_and_the_face_lines(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    layout = dataclasses.replace(build_layout, rocks=mocker.MagicMock())
    builder, parts = quarry_builder(layout, mocker)
    quarry_rocks = mocker.patch(f"{QUARRY_BUILD}.QuarryRocks")
    face_lines = mocker.patch.object(builder, "face_lines")
    result = terrain_result(mocker)
    paths = mocker.MagicMock()

    placed = builder.rocks(result, paths, ())

    quarry_rocks.assert_called_once_with(layout, parts["terrain"], COARSE_HEIGHT_SPACING)
    quarry_rocks.return_value.place.assert_called_once_with(
        result.featured.heights, result.roads, result.featured.areas, paths, (), face_lines.return_value
    )
    assert quarry_rocks.return_value.place.return_value == placed


def test_open_ground_is_the_ramps_the_scree_and_the_lanes_only(mocker: pytest_mock.MockerFixture) -> None:
    ramp, shelf_link, road = area("floor_ramp", (0, 0)), area("link", (0, 1)), area("rim_road", (0, 2))
    scree, lane, berm = area("scree_collapse", (1, 0)), area("main_climb", (1, 1)), area("safety_berm", (1, 2))
    result = mocker.MagicMock()
    result.network.ramps.return_value = (ramp,)
    result.network.links.return_value = (shelf_link,)
    result.roads = (ramp, shelf_link, road)
    result.featured.areas = (scree, lane, berm)
    result.featured.heights = np.zeros(ramp.mask.shape)
    climb = mocker.MagicMock()
    climb.lane.name = "main_climb"
    result.lanes = (climb,)

    mask = QuarryBuilder.open_ground(result)

    np.testing.assert_array_equal(ramp.mask | shelf_link.mask | scree.mask | lane.mask, mask)
