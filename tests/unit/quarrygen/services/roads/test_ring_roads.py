from typing import Any

import numpy as np
import pytest_mock

from quarrygen.constants import NORMAL_LINE_REACH, TERRACE_SHELF_CENTRE_COORDINATE
from quarrygen.services.layout.quarry_layout import Roads
from quarrygen.services.roads.ring_roads import RingRoadBuilder

RING_ROADS = "quarrygen.services.roads.ring_roads"
LINE_COUNT = 4
SHELF_HEIGHT = 14.0


def collaborators(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    parts = {name: mocker.MagicMock() for name in ("terrain", "lines", "search", "paths")}
    parts["lines"].count = LINE_COUNT
    return parts


def builder(roads: Roads, parts: dict[str, Any]) -> RingRoadBuilder:
    return RingRoadBuilder(roads, parts["terrain"], parts["lines"], parts["search"], parts["paths"])


def test_rim_road_runs_the_rim_offset_outside_the_outline(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    parts = collaborators(mocker)

    ring = builder(roads, parts).rim_road()

    np.testing.assert_allclose(np.full(LINE_COUNT, -roads.rim_road.offset), ring.offsets)
    np.testing.assert_allclose(ring.offsets, parts["paths"].ring.call_args.args[0])
    assert parts["paths"].ring.return_value is ring.road.centreline


def test_rim_road_follows_the_terrain_round_the_ring(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    rule_class = mocker.patch(f"{RING_ROADS}.FollowTerrain")
    parts = collaborators(mocker)

    ring = builder(roads, parts).rim_road()

    rule_class.assert_called_once_with(parts["terrain"], roads.smoothing_length, closed=True)
    assert rule_class.return_value is ring.road.height_rule


def test_rim_road_name_surface_and_width(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    road = builder(roads, collaborators(mocker)).rim_road().road

    assert ("rim_road", roads.surfaces.road, roads.rim_road.width) == (road.name, road.surface, road.width)


def test_shelf_loop_searches_every_normal_line_across_the_reach(
    roads: Roads,
    mocker: pytest_mock.MockerFixture,
) -> None:
    parts = collaborators(mocker)

    ring = builder(roads, parts).shelf_loop(SHELF_HEIGHT)

    _, indices, lowest, highest = parts["search"].solve.call_args.args
    np.testing.assert_array_equal(np.arange(LINE_COUNT), indices)
    np.testing.assert_allclose(
        [np.full(LINE_COUNT, -NORMAL_LINE_REACH), np.full(LINE_COUNT, NORMAL_LINE_REACH)], [lowest, highest]
    )
    assert parts["search"].solve.return_value is ring.offsets


def test_shelf_loop_finds_the_middle_of_the_shelf(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    parts = collaborators(mocker)
    parts["terrain"].terrace_coordinate.return_value = np.array([1.0, 1.5, 2.0])
    points = np.zeros((3, 2))

    builder(roads, parts).shelf_loop(SHELF_HEIGHT)

    field = parts["search"].solve.call_args.args[0]
    np.testing.assert_allclose(np.array([1.0, 1.5, 2.0]) - TERRACE_SHELF_CENTRE_COORDINATE, field(points))
    parts["terrain"].terrace_coordinate.assert_called_once_with(points)


def test_shelf_loop_is_level_at_the_shelf_height(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    rule_class = mocker.patch(f"{RING_ROADS}.FixedGrade")
    parts = collaborators(mocker)

    ring = builder(roads, parts).shelf_loop(SHELF_HEIGHT)

    rule_class.assert_called_once_with(SHELF_HEIGHT, SHELF_HEIGHT)
    parts["paths"].ring.assert_called_once_with(parts["search"].solve.return_value)
    assert (rule_class.return_value, parts["paths"].ring.return_value) == (ring.road.height_rule, ring.road.centreline)


def test_shelf_loop_name_surface_and_width(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    road = builder(roads, collaborators(mocker)).shelf_loop(SHELF_HEIGHT).road

    assert ("shelf_loop", roads.surfaces.road, roads.shelf_loop.width) == (road.name, road.surface, road.width)
