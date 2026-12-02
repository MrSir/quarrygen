import dataclasses
from typing import Any

import pytest

from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Roads
from quarrygen.services.layout.roads_section import RoadsReader, RoadsWriter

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


def test_write(roads_data: dict[str, Any], roads: Roads) -> None:
    assert roads_data == RoadsWriter().write(roads)


def test_write_then_read_round_trips(roads: Roads) -> None:
    assert roads == read(RoadsWriter().write(roads))
