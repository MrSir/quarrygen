import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import NORMAL_LINE_REACH, TERRACE_SHELF_CENTRE_COORDINATE
from quarrygen.services.layout.quarry_layout import RoadDetour, Roads, ShelfLoop
from quarrygen.services.roads.ring_roads import RingRoadBuilder
from tests.constants.layout import FLOAT_TOLERANCE

RING_ROADS = "quarrygen.services.roads.ring_roads"
LINE_COUNT = 4
SHELF_HEIGHT = 14.0
LINE_POINTS = np.array([[10.0, 0.0], [0.0, 10.0], [-10.0, 0.0], [0.0, -10.0]])
SOLVED_OFFSETS = (20.0, 21.0, 22.0, 23.0)
LOOP_OFFSET = -1.5
DETOUR = RoadDetour(180.0, 10.0, 9.5)
WRAPPED_DETOUR = RoadDetour(-180.0, 10.0, 2.0)


def collaborators(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    parts = {name: mocker.MagicMock() for name in ("terrain", "lines", "search", "paths")}
    parts["lines"].count = LINE_COUNT
    parts["lines"].points.side_effect = lambda indices, _: LINE_POINTS[indices]
    parts["terrain"].pit_centre = np.zeros(2)
    parts["search"].solve.return_value = np.array(SOLVED_OFFSETS)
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
    np.testing.assert_allclose(SOLVED_OFFSETS, ring.offsets)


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
    np.testing.assert_allclose(SOLVED_OFFSETS, parts["paths"].ring.call_args.args[0])
    assert (rule_class.return_value, parts["paths"].ring.return_value) == (ring.road.height_rule, ring.road.centreline)


def test_shelf_loop_shifts_by_its_offset_and_by_each_detour_near_its_angle(
    roads: Roads, mocker: pytest_mock.MockerFixture
) -> None:
    loop = ShelfLoop(roads.shelf_loop.width, LOOP_OFFSET, (DETOUR, WRAPPED_DETOUR))

    ring = builder(dataclasses.replace(roads, shelf_loop=loop), collaborators(mocker)).shelf_loop(SHELF_HEIGHT)

    np.testing.assert_allclose(
        np.asarray(SOLVED_OFFSETS) + LOOP_OFFSET + [0.0, 0.0, DETOUR.offset + WRAPPED_DETOUR.offset, 0.0],
        ring.offsets,
        atol=FLOAT_TOLERANCE,
    )


@pytest.mark.parametrize("fill_slope", [None, 4.6])
def test_shelf_loop_takes_its_own_fill_slope(
    fill_slope: float | None, roads: Roads, mocker: pytest_mock.MockerFixture
) -> None:
    loop = dataclasses.replace(roads.shelf_loop, fill_slope=fill_slope)

    road = builder(dataclasses.replace(roads, shelf_loop=loop), collaborators(mocker)).shelf_loop(SHELF_HEIGHT).road

    assert fill_slope == road.fill_slope


def test_shelf_loop_name_surface_and_width(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    road = builder(roads, collaborators(mocker)).shelf_loop(SHELF_HEIGHT).road

    assert ("shelf_loop", roads.surfaces.road, roads.shelf_loop.width) == (road.name, road.surface, road.width)
