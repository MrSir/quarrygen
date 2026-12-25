import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.build.quarry_build import QuarryBuilder
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Anchors,
    Features,
    QuarryLayout,
)
from tests.constants.build import QUARRY_BUILD
from tests.quarry_build_parts import quarry_builder, terrain_result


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
