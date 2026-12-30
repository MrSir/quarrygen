import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, RampBench, Roads, Terrace
from quarrygen.services.roads.ramp_builder import RampRoads, RampSpec
from quarrygen.services.roads.road_network import (
    RoadNetwork,
    RoadNetworkBuilder,
    RoadNetworkCarver,
    bench_areas,
    heights_with_roads,
    road_areas,
    road_network,
)
from tests.constants.roads import RAMP_BENCH, ROAD_LINK_LENGTH
from tests.constants.terrain import COARSE_HEIGHT_SPACING

ROAD_NETWORK = "quarrygen.services.roads.road_network"
SHELF_HEIGHT = 14.0
NAMES = (
    "rim_road",
    "entrance_road",
    "shelf_loop",
    "entrance_ramp_top_link",
    "entrance_ramp",
    "entrance_ramp_foot_link",
    "floor_ramp_top_link",
    "floor_ramp",
)


def named_roads(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    roads = {}
    for name in NAMES:
        road = mocker.MagicMock()
        road.name = name
        roads[name] = road
    return roads


def network(roads: dict[str, Any], with_foot_link: bool = True) -> RoadNetwork:
    return RoadNetwork(
        roads["rim_road"],
        roads["entrance_road"],
        roads["shelf_loop"],
        RampRoads(
            roads["entrance_ramp_top_link"],
            roads["entrance_ramp"],
            roads["entrance_ramp_foot_link"] if with_foot_link else None,
        ),
        RampRoads(roads["floor_ramp_top_link"], roads["floor_ramp"], None),
    )


def names(found: tuple[Any, ...]) -> list[str]:
    return [road.name for road in found]


@pytest.fixture
def roads_layout(quarry_layout: QuarryLayout, terrace: Terrace, roads: Roads) -> QuarryLayout:
    return dataclasses.replace(quarry_layout, terrace=terrace, roads=roads)


def test_ramps(mocker: pytest_mock.MockerFixture) -> None:
    assert ["entrance_ramp", "floor_ramp"] == names(network(named_roads(mocker)).ramps())


@pytest.mark.parametrize(
    ("with_foot_link", "expected"),
    [
        (True, ["entrance_ramp_top_link", "entrance_ramp_foot_link", "floor_ramp_top_link"]),
        (False, ["entrance_ramp_top_link", "floor_ramp_top_link"]),
    ],
)
def test_links_leave_out_a_missing_foot_link(
    with_foot_link: bool,
    expected: list[str],
    mocker: pytest_mock.MockerFixture,
) -> None:
    assert expected == names(network(named_roads(mocker), with_foot_link).links())


def test_carve_order_puts_the_ramps_last(mocker: pytest_mock.MockerFixture) -> None:
    expected = [
        "entrance_road",
        "rim_road",
        "shelf_loop",
        "entrance_ramp_top_link",
        "entrance_ramp_foot_link",
        "floor_ramp_top_link",
        "entrance_ramp",
        "floor_ramp",
    ]

    assert expected == names(network(named_roads(mocker)).carve_order())


def test_surface_order_puts_the_ramps_last(mocker: pytest_mock.MockerFixture) -> None:
    expected = [
        "rim_road",
        "entrance_road",
        "shelf_loop",
        "entrance_ramp_top_link",
        "entrance_ramp_foot_link",
        "floor_ramp_top_link",
        "entrance_ramp",
        "floor_ramp",
    ]

    assert expected == names(network(named_roads(mocker)).surface_order())


def test_junctions_chain_the_roads_from_the_entrance_to_the_floor_ramp(mocker: pytest_mock.MockerFixture) -> None:
    expected = (
        ("entrance_road", "rim_road"),
        ("rim_road", "entrance_ramp_top_link"),
        ("entrance_ramp_top_link", "entrance_ramp"),
        ("entrance_ramp", "entrance_ramp_foot_link"),
        ("entrance_ramp_foot_link", "shelf_loop"),
        ("shelf_loop", "floor_ramp_top_link"),
        ("floor_ramp_top_link", "floor_ramp"),
    )

    assert expected == network(named_roads(mocker)).junctions()


def test_junctions_without_a_foot_link_stop_at_the_ramp(mocker: pytest_mock.MockerFixture) -> None:
    junctions = network(named_roads(mocker), with_foot_link=False).junctions()

    assert [False, True] == [
        any("shelf_loop" in pair and "entrance_ramp_foot_link" in pair for pair in junctions),
        ("entrance_ramp_top_link", "entrance_ramp") in junctions,
    ]


def builder_parts(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    return {name: mocker.MagicMock() for name in ("ring_roads", "entrance_roads", "ramps")}


def build(roads: Roads, parts: dict[str, Any]) -> RoadNetwork:
    return RoadNetworkBuilder(roads, SHELF_HEIGHT, parts["ring_roads"], parts["entrance_roads"], parts["ramps"]).build()


def test_build_lays_the_ring_roads_and_the_entrance_road(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    parts = builder_parts(mocker)
    rim = parts["ring_roads"].rim_road.return_value
    loop = parts["ring_roads"].shelf_loop.return_value

    result = build(roads, parts)

    parts["ring_roads"].shelf_loop.assert_called_once_with(SHELF_HEIGHT)
    parts["entrance_roads"].build.assert_called_once_with(rim.road)
    assert (rim.road, loop.road, parts["entrance_roads"].build.return_value) == (
        result.rim_road,
        result.shelf_loop,
        result.entrance_road,
    )


def test_build_runs_the_entrance_ramp_from_the_rim_road_to_the_shelf_loop(
    roads: Roads,
    mocker: pytest_mock.MockerFixture,
) -> None:
    parts = builder_parts(mocker)
    rim = parts["ring_roads"].rim_road.return_value
    loop = parts["ring_roads"].shelf_loop.return_value
    expected = RampSpec(
        "entrance_ramp", roads.entrance_ramp, 0, roads.surfaces.ramp, roads.surfaces.road, ROAD_LINK_LENGTH
    )

    result = build(roads, parts)

    assert (expected, rim, loop) == parts["ramps"].build.call_args_list[0].args
    assert parts["ramps"].build.return_value is result.entrance_ramp


def test_build_runs_the_floor_ramp_from_the_shelf_loop_down_the_lower_face(
    roads: Roads,
    mocker: pytest_mock.MockerFixture,
) -> None:
    parts = builder_parts(mocker)
    loop = parts["ring_roads"].shelf_loop.return_value
    expected = RampSpec("floor_ramp", roads.floor_ramp, 1, roads.surfaces.ramp, roads.surfaces.road, ROAD_LINK_LENGTH)

    result = build(roads, parts)

    assert (expected, loop) == parts["ramps"].build.call_args_list[1].args
    assert parts["ramps"].build.return_value is result.floor_ramp


def test_carve_carves_in_order_and_protects_each_carved_footprint(mocker: pytest_mock.MockerFixture) -> None:
    roads = [mocker.MagicMock() for _ in range(3)]
    masks = [np.zeros((2, 2), dtype=np.bool_) for _ in range(3)]
    for index, mask in enumerate(masks):
        mask.flat[index] = True
    carver = mocker.MagicMock()
    seen: list[tuple[Any, list[list[bool]]]] = []

    def record(heights: FloatArray, road: Any, protected: BoolArray) -> FloatArray:
        seen.append((road, protected.tolist()))
        return heights + 1.0

    carver.carve.side_effect = record
    footprint = mocker.MagicMock()
    footprint.area.side_effect = lambda road: mocker.MagicMock(mask=masks[roads.index(road)])
    network_mock = mocker.MagicMock()
    network_mock.carved_roads.return_value = tuple(roads)
    network_mock.resurfaced_roads.return_value = ()

    result = RoadNetworkCarver(carver, footprint).carve(np.zeros((2, 2)), network_mock)

    assert [
        (roads[0], [[False, False], [False, False]]),
        (roads[1], [[True, False], [False, False]]),
        (roads[2], [[True, True], [False, False]]),
    ] == seen
    np.testing.assert_allclose(np.full((2, 2), 3.0), result)
    carver.resurface.assert_not_called()


def test_carve_lays_the_resurfaced_roads_in_order_after_every_carve(mocker: pytest_mock.MockerFixture) -> None:
    calls: list[str] = []

    def carve(heights: FloatArray, road: str, _: BoolArray) -> FloatArray:
        calls.append(f"carve {road}")
        return heights + 1.0

    def resurface(heights: FloatArray, road: str) -> FloatArray:
        calls.append(f"resurface {road}")
        return heights * 2.0

    carver = mocker.MagicMock()
    carver.carve.side_effect = carve
    carver.resurface.side_effect = resurface
    footprint = mocker.MagicMock()
    footprint.area.return_value.mask = np.zeros((2, 2), dtype=np.bool_)
    network_mock = mocker.MagicMock()
    network_mock.carved_roads.return_value = ("rim", "bench")
    network_mock.resurfaced_roads.return_value = ("rim", "ramp")

    result = RoadNetworkCarver(carver, footprint).carve(np.zeros((2, 2)), network_mock)

    assert ["carve rim", "carve bench", "resurface rim", "resurface ramp"] == calls
    np.testing.assert_allclose(np.full((2, 2), 8.0), result)


def test_carved_roads_replace_the_ramps_and_links_by_their_benches(mocker: pytest_mock.MockerFixture) -> None:
    roads = named_roads(mocker)
    benches = (mocker.MagicMock(), mocker.MagicMock())
    benched = dataclasses.replace(network(roads), benches=benches)

    assert (roads["entrance_road"], roads["rim_road"], roads["shelf_loop"], benches[0].road, benches[1].road) == (
        benched.carved_roads()
    )
    assert benched.carve_order() == benched.resurfaced_roads()


def test_carved_roads_are_the_carve_order_without_benches(mocker: pytest_mock.MockerFixture) -> None:
    plain = network(named_roads(mocker))

    assert (plain.carve_order(), ()) == (plain.carved_roads(), plain.resurfaced_roads())


def test_road_network_needs_a_roads_section(roads_layout: QuarryLayout) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        road_network(dataclasses.replace(roads_layout, roads=None))

    assert "layout.roads: missing" == str(error_info.value)


def test_road_network_wires_the_builders_on_one_set_of_normal_lines(
    roads_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    patched = {
        name: mocker.patch(f"{ROAD_NETWORK}.{name}")
        for name in (
            "pit_height_field",
            "sample_outline",
            "NormalLines",
            "NormalLineSearch",
            "RoadPaths",
            "RingRoadBuilder",
            "EntranceRoadBuilder",
            "RampBuilder",
            "RoadNetworkBuilder",
        )
    }
    terrain = patched["pit_height_field"].return_value
    lines = patched["NormalLines"].return_value
    search = patched["NormalLineSearch"].return_value
    paths = patched["RoadPaths"].return_value
    roads = roads_layout.roads

    result = road_network(roads_layout)

    patched["sample_outline"].assert_called_once_with(roads_layout.outline)
    patched["NormalLines"].assert_called_once_with(patched["sample_outline"].return_value)
    patched["RingRoadBuilder"].assert_called_once_with(roads, terrain, lines, search, paths)
    patched["EntranceRoadBuilder"].assert_called_once_with(roads, terrain, paths)
    patched["RampBuilder"].assert_called_once_with(terrain, lines, search, paths)
    patched["RoadNetworkBuilder"].assert_called_once_with(
        roads,
        terrain.shelf_height,
        patched["RingRoadBuilder"].return_value,
        patched["EntranceRoadBuilder"].return_value,
        patched["RampBuilder"].return_value,
    )
    assert patched["RoadNetworkBuilder"].return_value.build.return_value == result


def test_heights_with_roads_needs_a_roads_section(roads_layout: QuarryLayout) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        heights_with_roads(dataclasses.replace(roads_layout, roads=None))

    assert "layout.roads: missing" == str(error_info.value)


@pytest.mark.parametrize(
    ("spacing", "expected_spacing"),
    [(None, HEIGHT_GRID_SPACING), (COARSE_HEIGHT_SPACING, COARSE_HEIGHT_SPACING)],
)
def test_heights_with_roads_carves_the_network_into_the_bare_heights(
    spacing: float | None,
    expected_spacing: float,
    roads_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    heights = mocker.patch(f"{ROAD_NETWORK}.heights", return_value=np.zeros((3, 4)))
    network_factory = mocker.patch(f"{ROAD_NETWORK}.road_network")
    carver_class = mocker.patch(f"{ROAD_NETWORK}.RoadCarver")
    footprint_class = mocker.patch(f"{ROAD_NETWORK}.RoadFootprint")
    network_carver_class = mocker.patch(f"{ROAD_NETWORK}.RoadNetworkCarver")
    roads = roads_layout.roads
    assert roads is not None

    result = heights_with_roads(roads_layout) if spacing is None else heights_with_roads(roads_layout, spacing)

    heights.assert_called_once_with(roads_layout, expected_spacing, None)
    carver_class.assert_called_once_with(roads.crossfall, roads.shoulder, expected_spacing)
    footprint_class.assert_called_once_with((3, 4), expected_spacing)
    network_carver_class.assert_called_once_with(carver_class.return_value, footprint_class.return_value)
    network_carver_class.return_value.carve.assert_called_once_with(heights.return_value, network_factory.return_value)
    network_factory.assert_called_once_with(roads_layout)
    assert network_carver_class.return_value.carve.return_value == result


def test_heights_with_roads_carves_a_given_network_without_laying_out_another(
    roads_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    heights = mocker.patch(f"{ROAD_NETWORK}.heights", return_value=np.zeros((3, 4)))
    network_factory = mocker.patch(f"{ROAD_NETWORK}.road_network")
    carver_class = mocker.patch(f"{ROAD_NETWORK}.RoadCarver")
    footprint_class = mocker.patch(f"{ROAD_NETWORK}.RoadFootprint")
    network_carver_class = mocker.patch(f"{ROAD_NETWORK}.RoadNetworkCarver")
    given = mocker.MagicMock()

    result = heights_with_roads(roads_layout, COARSE_HEIGHT_SPACING, given)

    network_factory.assert_not_called()
    carver_class.assert_called_once()
    footprint_class.assert_called_once_with((3, 4), COARSE_HEIGHT_SPACING)
    network_carver_class.return_value.carve.assert_called_once_with(heights.return_value, given)
    assert network_carver_class.return_value.carve.return_value == result


def test_heights_with_roads_gives_the_bare_heights_the_given_outline_distances(
    roads_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    heights = mocker.patch(f"{ROAD_NETWORK}.heights", return_value=np.zeros((3, 4)))
    for name in ("RoadCarver", "RoadFootprint", "RoadNetworkCarver"):
        mocker.patch(f"{ROAD_NETWORK}.{name}")
    distances = np.zeros((3, 4))

    heights_with_roads(roads_layout, COARSE_HEIGHT_SPACING, mocker.MagicMock(), distances)

    heights.assert_called_once_with(roads_layout, COARSE_HEIGHT_SPACING, distances)


@pytest.mark.parametrize(
    ("spacing", "expected_spacing"),
    [(None, HEIGHT_GRID_SPACING), (COARSE_HEIGHT_SPACING, COARSE_HEIGHT_SPACING)],
)
def test_road_areas_gives_one_area_per_road_in_surface_order(
    spacing: float | None,
    expected_spacing: float,
    mocker: pytest_mock.MockerFixture,
) -> None:
    footprint_class = mocker.patch(f"{ROAD_NETWORK}.RoadFootprint")
    footprint_class.return_value.area.side_effect = lambda road: ("area", road)
    network_mock = mocker.MagicMock()
    network_mock.surface_order.return_value = ("first", "second")

    result = road_areas(network_mock, (3, 4)) if spacing is None else road_areas(network_mock, (3, 4), spacing)

    footprint_class.assert_called_once_with((3, 4), expected_spacing)
    assert (("area", "first"), ("area", "second")) == result


def test_build_lays_no_benches_without_a_ramp_bench(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    builder = mocker.patch(f"{ROAD_NETWORK}.BenchBuilder")

    assert () == build(roads, builder_parts(mocker)).benches
    builder.assert_not_called()


def test_build_lays_a_bench_under_each_ramp_on_its_own_face(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    builder = mocker.patch(f"{ROAD_NETWORK}.BenchBuilder")
    parts = builder_parts(mocker)
    bench = RampBench(*RAMP_BENCH)

    result = build(dataclasses.replace(roads, ramp_bench=bench), parts)

    builder.assert_called_once_with(bench)
    calls = [call.args for call in builder.return_value.build.call_args_list]
    assert [("entrance_ramp", 0), ("floor_ramp", 1)] == [(spec.name, spec.face) for spec, _ in calls]
    assert [result.entrance_ramp, result.floor_ramp] == [ramp for _, ramp in calls]
    assert 2 == len(result.benches)


def test_bench_areas_gives_one_area_per_bench(mocker: pytest_mock.MockerFixture) -> None:
    footprint = mocker.patch(f"{ROAD_NETWORK}.RoadFootprint")
    footprint.return_value.area.side_effect = lambda road: f"area of {road}"
    benches = tuple(mocker.MagicMock(road=name) for name in ("first", "second"))

    result = bench_areas(mocker.MagicMock(benches=benches), (4, 5), COARSE_HEIGHT_SPACING)

    footprint.assert_called_once_with((4, 5), COARSE_HEIGHT_SPACING)
    assert ("area of first", "area of second") == result
