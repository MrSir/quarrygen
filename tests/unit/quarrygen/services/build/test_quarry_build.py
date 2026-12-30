import dataclasses

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.build.quarry_build import QuarryBuilder, build
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    QuarryLayout,
    RockGarden,
)
from quarrygen.services.walls.wall_runs import WallRun, WallSpan
from tests.boulder_support import boulder_fill, small_garden, with_rock_garden
from tests.constants.build import QUARRY_BUILD, SHAPE
from tests.constants.terrain import COARSE_HEIGHT_SPACING
from tests.quarry_build_parts import area, quarry_builder, terrain_result


def test_terrain_carves_the_roads_then_applies_the_features_with_the_climb_lanes(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{QUARRY_BUILD}.{name}")
        for name in ("road_network", "heights_with_roads", "road_areas", "climb_lanes", "feature_set", "vertex_grid")
    }
    carved = patched["heights_with_roads"].return_value
    builder, parts = quarry_builder(build_layout, mocker)

    result = builder.terrain()

    distances = parts["terrain"].outline_distances.return_value
    patched["vertex_grid"].assert_called_once_with(
        build_layout.map_size.width, build_layout.map_size.depth, COARSE_HEIGHT_SPACING
    )
    parts["terrain"].outline_distances.assert_called_once_with(patched["vertex_grid"].return_value)
    assert distances is result.outline_distances

    patched["road_network"].assert_called_once_with(build_layout)
    patched["heights_with_roads"].assert_called_once_with(
        build_layout, COARSE_HEIGHT_SPACING, patched["road_network"].return_value, distances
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
        patched["road_network"].return_value,
    )
    patched["feature_set"].return_value.apply.assert_called_once_with(carved)
    assert (
        patched["road_network"].return_value,
        patched["road_areas"].return_value,
        patched["climb_lanes"].return_value,
        patched["feature_set"].return_value.apply.return_value,
    ) == (result.network, result.roads, result.lanes, result.featured)


def test_build_builds_on_its_terrain(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    terrain = mocker.patch(f"{QUARRY_BUILD}.QuarryBuilder.terrain")
    build_on = mocker.patch(f"{QUARRY_BUILD}.QuarryBuilder.build_on")
    builder, _ = quarry_builder(build_layout, mocker)

    result = builder.build()

    terrain.assert_called_once()
    build_on.assert_called_once_with(terrain.return_value)
    assert build_on.return_value == result


def test_build_on_needs_the_playable_bounds(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    for name in ("forest_paths", "with_trail", "anchors", "forest_mask", "benchmark_route", "lifted"):
        mocker.patch(f"{QUARRY_BUILD}.QuarryBuilder.{name}")
    mocker.patch(f"{QUARRY_BUILD}.vertex_grid")
    mocker.patch(f"{QUARRY_BUILD}.surface_map")
    mocker.patch(f"{QUARRY_BUILD}.AnchorPlacer")
    mocker.patch(f"{QUARRY_BUILD}.GridSampler")
    builder, _ = quarry_builder(dataclasses.replace(build_layout, playable_bounds=None), mocker)

    with pytest.raises(LayoutFormatError) as error_info:
        builder.build_on(terrain_result(mocker, ()))

    assert "layout.map.playable_bounds: missing" == str(error_info.value)


def test_build_on_puts_together_heights_surfaces_forest_anchors_route_trail_and_fences(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    result_terrain = terrain_result(mocker, (area("start_pad", (1, 2)),))
    methods = {
        name: mocker.patch(f"{QUARRY_BUILD}.QuarryBuilder.{name}")
        for name in ("forest_paths", "with_trail", "anchors", "forest_mask", "benchmark_route", "lifted")
    }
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

    result = builder.build_on(result_terrain)

    paths = methods["forest_paths"].return_value
    grid = patched["vertex_grid"].return_value
    patched["vertex_grid"].assert_called_once_with(
        build_layout.map_size.width, build_layout.map_size.depth, COARSE_HEIGHT_SPACING
    )
    methods["forest_paths"].assert_called_once_with(result_terrain.network)
    methods["with_trail"].assert_called_once_with(result_terrain, paths)
    patched["AnchorPlacer"].assert_called_once_with(trailed.featured.heights, COARSE_HEIGHT_SPACING)
    methods["anchors"].assert_called_once_with(trailed, paths, patched["AnchorPlacer"].return_value)
    parts["terrain"].terrace_coordinate.assert_called_once_with(grid, result_terrain.outline_distances)
    parts["terrain"].outline_distances.assert_not_called()
    patched["surface_map"].assert_called_once_with(
        build_layout,
        parts["terrain"].terrace_coordinate.return_value,
        trailed.featured.areas + trailed.trails + trailed.roads,
    )
    methods["forest_mask"].assert_called_once_with(trailed, paths)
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


def test_wall_names_are_empty_without_a_walls_section(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    builder, _ = quarry_builder(build_layout, mocker)

    assert () == builder.wall_names(terrain_result(mocker))


def test_wall_names_are_the_names_of_the_wall_spans(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    builder, _ = quarry_builder(dataclasses.replace(build_layout, walls=mocker.MagicMock()), mocker)
    wall_builder = mocker.patch.object(builder, "wall_builder")
    spans = (WallSpan("Upper01", 0, WallRun(0.0, 30.0), 0.0, 30.0), WallSpan("Lower01", 1, WallRun(5.0, 9.0), 5.0, 9.0))
    wall_builder.return_value.spans.return_value = spans
    result = terrain_result(mocker)

    names = builder.wall_names(result)

    wall_builder.assert_called_once_with(result)
    assert ("Upper01", "Lower01") == names


def test_wall_builder_needs_a_walls_section(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = quarry_builder(build_layout, mocker)

    with pytest.raises(LayoutFormatError, match=r"^layout\.walls: missing$"):
        builder.wall_builder(terrain_result(mocker))


def test_wall_builder_plans_on_the_featured_heights_and_the_open_ground(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    layout = dataclasses.replace(build_layout, walls=mocker.MagicMock())
    builder, parts = quarry_builder(layout, mocker)
    patched = {name: mocker.patch(f"{QUARRY_BUILD}.{name}") for name in ("WallGround", "WallPlanner", "wall_lines")}
    wall_class = mocker.patch(f"{QUARRY_BUILD}.QuarryWallBuilder")
    open_ground = mocker.patch.object(builder, "open_ground")
    result = terrain_result(mocker)

    built = builder.wall_builder(result)

    patched["WallGround"].assert_called_once_with(
        open_ground.return_value, result.featured.heights, COARSE_HEIGHT_SPACING
    )
    patched["WallPlanner"].assert_called_once_with(layout.walls, patched["WallGround"].return_value)
    patched["wall_lines"].assert_called_once_with(layout, parts["terrain"], result.network)
    wall_class.assert_called_once_with(
        layout.walls,
        patched["wall_lines"].return_value,
        parts["terrain"].pit_centre,
        patched["WallPlanner"].return_value,
    )
    assert wall_class.return_value == built


def test_rocks_are_empty_without_a_rocks_section(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = quarry_builder(build_layout, mocker)
    quarry_rocks = mocker.patch(f"{QUARRY_BUILD}.QuarryRocks")

    assert () == builder.rocks(terrain_result(mocker), mocker.MagicMock(), ())
    quarry_rocks.assert_not_called()


@pytest.mark.parametrize("garden", [None, small_garden()])
def test_rock_garden_rocks_are_empty_without_boulders(
    garden: RockGarden | None, build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    fill = mocker.patch(f"{QUARRY_BUILD}.RockGardenFill")
    builder, _ = quarry_builder(with_rock_garden(build_layout, garden), mocker)

    assert () == builder.rock_garden_rocks(FeatureResult(np.zeros(SHAPE), (), 1.0))
    fill.assert_not_called()


def test_rock_garden_rocks_are_empty_without_features(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    builder, _ = quarry_builder(dataclasses.replace(build_layout, features=None), mocker)

    assert () == builder.rock_garden_rocks(FeatureResult(np.zeros(SHAPE), ()))


@pytest.mark.parametrize("level", [0.0, -3.5])
def test_rock_garden_rocks_fill_the_ditch_in_the_featured_terrain(
    level: float, build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    fill = mocker.patch(f"{QUARRY_BUILD}.RockGardenFill")
    garden = small_garden(boulders=boulder_fill())
    featured = FeatureResult(np.zeros(SHAPE), (), level)
    builder, _ = quarry_builder(with_rock_garden(build_layout, garden), mocker)

    result = builder.rock_garden_rocks(featured)

    fill.assert_called_once_with(garden, garden.boulders, featured.heights, level, COARSE_HEIGHT_SPACING)
    assert fill.return_value.place.return_value == result


def test_rock_garden_rocks_need_the_ground_level(build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = quarry_builder(with_rock_garden(build_layout, small_garden(boulders=boulder_fill())), mocker)

    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden: missing"):
        builder.rock_garden_rocks(FeatureResult(np.zeros(SHAPE), ()))


@pytest.mark.parametrize("has_walls", [False, True])
def test_rocks_are_placed_on_the_featured_terrain_the_face_lines_and_the_walls(
    has_walls: bool, build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    walls = mocker.MagicMock() if has_walls else None
    layout = dataclasses.replace(build_layout, rocks=mocker.MagicMock(), walls=walls)
    builder, parts = quarry_builder(layout, mocker)
    quarry_rocks = mocker.patch(f"{QUARRY_BUILD}.QuarryRocks")
    face_lines = mocker.patch.object(builder, "face_lines")
    wall_builder = mocker.patch.object(builder, "wall_builder")
    result = terrain_result(mocker)
    paths = mocker.MagicMock()

    placed = builder.rocks(result, paths, ())

    quarry_rocks.assert_called_once_with(layout, parts["terrain"], COARSE_HEIGHT_SPACING)
    quarry_rocks.return_value.place.assert_called_once_with(
        result.featured.heights,
        result.roads,
        result.featured.areas,
        paths,
        (),
        face_lines.return_value,
        wall_builder.return_value if has_walls else None,
    )
    assert [mocker.call(result)] * has_walls == wall_builder.call_args_list
    assert quarry_rocks.return_value.place.return_value == placed


def test_open_ground_is_the_ramps_the_links_the_scree_the_lanes_and_the_rubble_slopes_without_their_banks(
    mocker: pytest_mock.MockerFixture,
) -> None:
    ramp, shelf_link, road = area("floor_ramp", (0, 0)), area("link", (0, 1)), area("rim_road", (0, 2))
    scree, lane, berm = area("scree_collapse", (1, 0)), area("main_climb", (1, 1)), area("safety_berm", (1, 2))
    result = mocker.MagicMock()
    result.network.ramps.return_value = (ramp,)
    result.network.links.return_value = (shelf_link,)
    result.roads = (ramp, shelf_link, road)
    lane_bank, rubble = area("main_climb_bank", (2, 0)), area("rubble", (2, 1))
    rubble_bank = area("rubble_bank", (2, 2))
    result.featured.areas = (scree, lane, berm, lane_bank, rubble, rubble_bank)
    result.rubble_slopes = ("rubble",)
    result.featured.heights = np.zeros(ramp.mask.shape)
    climb = mocker.MagicMock()
    climb.lane.name = "main_climb"
    result.lanes = (climb,)

    mask = QuarryBuilder.open_ground(result)

    np.testing.assert_array_equal(ramp.mask | shelf_link.mask | scree.mask | lane.mask | rubble.mask, mask)
