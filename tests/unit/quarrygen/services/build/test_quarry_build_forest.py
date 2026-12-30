import dataclasses

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.build.quarry_build import QuarryBuilder
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Forest,
    QuarryLayout,
    Roads,
)
from tests.constants.build import QUARRY_BUILD, SHAPE
from tests.constants.terrain import COARSE_HEIGHT_SPACING
from tests.quarry_build_parts import area, quarry_builder, terrain_result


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


def test_with_trail_keeps_the_ground_level_of_the_rock_garden(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    mocker.patch(f"{QUARRY_BUILD}.TrailCarver")
    given = terrain_result(mocker)
    given = dataclasses.replace(given, featured=dataclasses.replace(given.featured, garden_level=2.5))
    builder, _ = quarry_builder(build_layout, mocker)

    assert 2.5 == builder.with_trail(given, mocker.MagicMock()).featured.garden_level


def test_footprints_of_no_areas_are_empty() -> None:
    np.testing.assert_array_equal(np.zeros(SHAPE, dtype=np.bool_), QuarryBuilder.footprints((), SHAPE))
