import dataclasses
from typing import Any

import pytest

from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import RampBench, RoadDetour, Roads, ShelfLoop
from quarrygen.services.layout.roads_section import RoadsReader, RoadsWriter
from tests.constants.roads import RAMP_BENCH

ROADS_PATH = "layout.roads"


def read(data: dict[str, Any]) -> Roads:
    return RoadsReader().read(LayoutFields(data, ROADS_PATH))


def test_read(roads_data: dict[str, Any], roads: Roads) -> None:
    assert roads == read(roads_data)


@pytest.mark.parametrize(("direction", "expected"), [("clockwise", True), ("counterclockwise", False)])
def test_read_ramp_direction(direction: str, expected: bool, roads_data: dict[str, Any]) -> None:
    roads_data["floor_ramp"]["direction"] = direction

    assert expected is read(roads_data).floor_ramp.clockwise


def test_read_accepts_no_crossfall(roads_data: dict[str, Any], roads: Roads) -> None:
    roads_data["crossfall"] = 0

    assert dataclasses.replace(roads, crossfall=0.0) == read(roads_data)


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("crossfall",), 1.0, "crossfall: must be greater than -1e-09 and less than 1.0, is 1.0"),
        (("crossfall",), -0.01, "crossfall: must be greater than -1e-09 and less than 1.0, is -0.01"),
        (("smoothing_length",), 0.0, "smoothing_length: must be greater than 0, is 0.0"),
        (("link_length",), -5.0, "link_length: must be greater than 0, is -5.0"),
        (("surfaces", "road"), "", "surfaces.road: must not be empty"),
        (("surfaces", "ramp"), 7, "surfaces.ramp: must be a string"),
        (("shoulder", "width"), 0.0, "shoulder.width: must be greater than 0, is 0.0"),
        (("shoulder", "slope"), -1.0, "shoulder.slope: must be greater than 0, is -1.0"),
        (("rim_road", "width"), 0.0, "rim_road.width: must be greater than 0, is 0.0"),
        (("rim_road", "offset"), 0.0, "rim_road.offset: must be greater than 0, is 0.0"),
        (("entrance_road", "width"), -8.0, "entrance_road.width: must be greater than 0, is -8.0"),
        (("entrance_road", "points"), [], "entrance_road.points: needs at least 1 points, has 0"),
        (("entrance_road", "points"), [[1.0]], "entrance_road.points[0]: must be a list of 2 numbers"),
        (("shelf_loop", "width"), 0.0, "shelf_loop.width: must be greater than 0, is 0.0"),
        (("entrance_ramp", "width"), 0.0, "entrance_ramp.width: must be greater than 0, is 0.0"),
        (("entrance_ramp", "grade"), 0.0, "entrance_ramp.grade: must be greater than 0.0 and less than 1.0, is 0.0"),
        (("floor_ramp", "grade"), 1.0, "floor_ramp.grade: must be greater than 0.0 and less than 1.0, is 1.0"),
        (("floor_ramp", "start_angle_degrees"), "north", "floor_ramp.start_angle_degrees: must be a number"),
        (
            ("floor_ramp", "direction"),
            "left",
            "floor_ramp.direction: must be one of ['clockwise', 'counterclockwise'], is 'left'",
        ),
        (("entrance_ramp", "face_offset"), None, "entrance_ramp.face_offset: must be a number"),
        (("shoulder",), [], "shoulder: must be an object"),
        (("shoulder", "cut_slope"), 0.0, "shoulder.cut_slope: must be greater than 0, is 0.0"),
        (("shoulder", "cut_slope"), None, "shoulder.cut_slope: must be a number"),
        (("shelf_loop", "offset"), "in", "shelf_loop.offset: must be a number"),
        (("shelf_loop", "offset"), float("nan"), "shelf_loop.offset: must be finite"),
        (("shelf_loop", "fill_slope"), -1.0, "shelf_loop.fill_slope: must be greater than 0, is -1.0"),
        (("shelf_loop", "detours"), {}, "shelf_loop.detours: must be a list"),
        (
            ("shelf_loop", "detours"),
            [{"angle_degrees": 40.0, "spread_degrees": 0.0, "offset": 9.5}],
            "shelf_loop.detours[0].spread_degrees: must be greater than 0, is 0.0",
        ),
        (
            ("shelf_loop", "detours"),
            [{"angle_degrees": 40.0, "spread_degrees": 12.0}],
            "shelf_loop.detours[0].offset: missing",
        ),
    ],
)
def test_read_rejects_bad_values(path: tuple[str, ...], value: Any, message: str, roads_data: dict[str, Any]) -> None:
    section = roads_data
    for key in path[:-1]:
        section = section[key]
    section[path[-1]] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(roads_data)

    assert f"{ROADS_PATH}.{message}" == str(error_info.value)


@pytest.mark.parametrize(
    "path",
    [
        ("surfaces",),
        ("crossfall",),
        ("shoulder",),
        ("smoothing_length",),
        ("link_length",),
        ("rim_road",),
        ("entrance_road",),
        ("shelf_loop",),
        ("entrance_ramp",),
        ("floor_ramp",),
        ("surfaces", "road"),
        ("shoulder", "slope"),
        ("rim_road", "offset"),
        ("entrance_road", "points"),
        ("shelf_loop", "width"),
        ("floor_ramp", "start_angle_degrees"),
        ("floor_ramp", "direction"),
        ("entrance_ramp", "face_offset"),
    ],
)
def test_read_rejects_missing_values(path: tuple[str, ...], roads_data: dict[str, Any]) -> None:
    section = roads_data
    for key in path[:-1]:
        section = section[key]
    del section[path[-1]]

    with pytest.raises(LayoutFormatError) as error_info:
        read(roads_data)

    assert f"{ROADS_PATH}.{'.'.join(path)}: missing" == str(error_info.value)


def test_read_takes_one_shoulder_slope_and_a_plain_shelf_loop_by_default(roads_data: dict[str, Any]) -> None:
    result = read(roads_data)
    loop = result.shelf_loop

    assert (None, 0.0, (), None) == (result.shoulder.cut_slope, loop.offset, loop.detours, loop.fill_slope)
    assert result.shoulder.slope == result.shoulder.steepest_cut()


def test_the_cut_slope_the_loop_offset_its_detours_and_its_fill_slope_round_trip(roads_data: dict[str, Any]) -> None:
    roads_data["shoulder"]["cut_slope"] = 4.6
    roads_data["shelf_loop"].update({
        "offset": -1.5,
        "fill_slope": 4.5,
        "detours": [
            {"angle_degrees": 40.0, "spread_degrees": 12.0, "offset": 9.5},
            {"angle_degrees": -172.0, "spread_degrees": 10.0, "offset": -8.0},
        ],
    })
    roads = read(roads_data)

    assert 4.6 == roads.shoulder.steepest_cut()
    assert (
        ShelfLoop(roads.shelf_loop.width, -1.5, (RoadDetour(40.0, 12.0, 9.5), RoadDetour(-172.0, 10.0, -8.0)), 4.5)
        == roads.shelf_loop
    )
    assert roads_data == RoadsWriter().write(roads)


def test_write(roads_data: dict[str, Any], roads: Roads) -> None:
    assert roads_data == RoadsWriter().write(roads)


def bench_data() -> dict[str, Any]:
    return dict(zip(("wall_verge", "edge_verge", "fill_slope"), RAMP_BENCH, strict=True))


def test_read_leaves_out_a_missing_ramp_bench(roads_data: dict[str, Any]) -> None:
    assert read(roads_data).ramp_bench is None


def test_a_ramp_bench_round_trips(roads_data: dict[str, Any]) -> None:
    roads_data["ramp_bench"] = bench_data()

    found = read(roads_data)

    assert RampBench(*RAMP_BENCH) == found.ramp_bench
    assert roads_data == RoadsWriter().write(found)


@pytest.mark.parametrize("value", [-0.1, 1000.0, float("nan"), float("inf"), "1", None])
@pytest.mark.parametrize("key", ["wall_verge", "edge_verge", "fill_slope"])
def test_read_rejects_a_bad_ramp_bench_value(key: str, value: Any, roads_data: dict[str, Any]) -> None:
    roads_data["ramp_bench"] = {**bench_data(), key: value}

    with pytest.raises(LayoutFormatError) as error_info:
        read(roads_data)

    assert error_info.value.field_path.endswith(f"ramp_bench.{key}") is True


def test_write_then_read_round_trips(roads: Roads) -> None:
    assert roads == read(RoadsWriter().write(roads))
