import dataclasses
from typing import Any

import pytest

from quarrygen.services.layout.anchors_section import AnchorsReader, AnchorsWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import AnchorLeg, Anchors, PathLeg

ANCHORS_PATH = "layout.anchors"


def read(data: dict[str, Any]) -> Anchors:
    return AnchorsReader().read(LayoutFields(data, ANCHORS_PATH))


def set_value(data: dict[str, Any], path: tuple[str | int, ...], value: Any) -> None:
    section: Any = data
    for key in path[:-1]:
        section = section[key]
    section[path[-1]] = value


def test_read(anchors_data: dict[str, Any], anchors: Anchors) -> None:
    assert anchors == read(anchors_data)


def test_read_accepts_no_courses(anchors_data: dict[str, Any]) -> None:
    anchors_data["courses"] = []

    assert () == read(anchors_data).courses


@pytest.mark.parametrize(
    ("leg", "expected"),
    [
        ({"path": "shelf_loop"}, PathLeg("shelf_loop")),
        ({"path": "shelf_loop", "direction": "counterclockwise"}, PathLeg("shelf_loop", None, False)),
        ({"path": "shelf_loop", "direction": "clockwise"}, PathLeg("shelf_loop", None, True)),
        ({"path": "shelf_loop", "to": [1.0, 2.0]}, PathLeg("shelf_loop", (1.0, 2.0))),
        ({"anchors": ["first", "second"]}, AnchorLeg(("first", "second"))),
        ({"anchors": ["first"], "path": "ignored"}, AnchorLeg(("first",))),
    ],
)
def test_read_benchmark_leg(leg: dict[str, Any], expected: PathLeg | AnchorLeg, anchors_data: dict[str, Any]) -> None:
    anchors_data["benchmark_route"]["legs"] = [leg]

    assert (expected,) == read(anchors_data).benchmark_route.legs


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("entrance", "boom_gate"), 0.0),
        (("entrance", "free_roam_start"), 0.0),
        (("pick_up", "distance"), 0.0),
    ],
)
def test_read_accepts_edge_values(path: tuple[str, ...], value: float, anchors_data: dict[str, Any]) -> None:
    set_value(anchors_data, path, value)
    found: Any = read(anchors_data)
    for key in path:
        found = getattr(found, key)

    assert value == found


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("start_max_slope",), 0.0, "start_max_slope: must be greater than 0, is 0.0"),
        (("entrance", "boom_gate"), -1.0, "entrance.boom_gate: must be at least 0, is -1.0"),
        (("entrance", "free_roam_start"), -1.0, "entrance.free_roam_start: must be at least 0, is -1.0"),
        (("entrance",), [], "entrance: must be an object"),
        (("courses",), {}, "courses: must be a list"),
        (("courses", 0, "name"), "", "courses[0].name: must not be empty"),
        (("courses", 0, "points"), [], "courses[0].points: needs at least 2 points, has 0"),
        (
            ("courses", 0, "points"),
            [{"name": "start", "position": [1.0, 2.0]}],
            "courses[0].points: needs at least 2 points, has 1",
        ),
        (("courses", 0, "points", 1, "name"), "", "courses[0].points[1].name: must not be empty"),
        (
            ("courses", 0, "points", 1, "name"),
            "start",
            "courses[0].points: names must be unique, are ['start', 'start', 'lane_end']",
        ),
        (("courses", 0, "points", 2, "position"), [1.0], "courses[0].points[2].position: must be a list of 2 numbers"),
        (("pick_up", "name"), "", "pick_up.name: must not be empty"),
        (("pick_up", "heap"), "", "pick_up.heap: must not be empty"),
        (("pick_up", "distance"), -1.0, "pick_up.distance: must be at least 0, is -1.0"),
        (("pick_up", "exit_gate"), [1.0, "a"], "pick_up.exit_gate[1]: must be a number"),
        (("benchmark_route", "spacing"), 0.0, "benchmark_route.spacing: must be greater than 0, is 0.0"),
        (("benchmark_route", "legs"), [], "benchmark_route.legs: needs at least 1 leg"),
        (("benchmark_route", "legs", 0, "path"), "", "benchmark_route.legs[0].path: must not be empty"),
        (("benchmark_route", "legs", 1, "to"), [1.0], "benchmark_route.legs[1].to: must be a list of 2 numbers"),
        (
            ("benchmark_route", "legs", 1, "direction"),
            "up",
            "benchmark_route.legs[1].direction: must be one of ['clockwise', 'counterclockwise'], is 'up'",
        ),
        (("benchmark_route", "legs", 3, "anchors"), [], "benchmark_route.legs[3].anchors: must not be empty"),
        (
            ("benchmark_route", "legs", 3, "anchors"),
            ["first", ""],
            "benchmark_route.legs[3].anchors[1]: must be a non-empty string",
        ),
    ],
)
def test_read_rejects_bad_values(
    path: tuple[str | int, ...], value: Any, message: str, anchors_data: dict[str, Any]
) -> None:
    set_value(anchors_data, path, value)

    with pytest.raises(LayoutFormatError) as error_info:
        read(anchors_data)

    assert f"{ANCHORS_PATH}.{message}" == str(error_info.value)


def test_read_rejects_repeated_course_names(anchors_data: dict[str, Any]) -> None:
    anchors_data["courses"].append(anchors_data["courses"][0])

    with pytest.raises(LayoutFormatError) as error_info:
        read(anchors_data)

    assert f"{ANCHORS_PATH}.courses: names must be unique, are ['balance', 'balance']" == str(error_info.value)


@pytest.mark.parametrize(
    "path",
    [
        ("start_max_slope",),
        ("entrance",),
        ("courses",),
        ("pick_up",),
        ("benchmark_route",),
        ("entrance", "boom_gate"),
        ("entrance", "free_roam_start"),
        ("pick_up", "name"),
        ("pick_up", "heap"),
        ("pick_up", "distance"),
        ("pick_up", "exit_gate"),
        ("benchmark_route", "spacing"),
        ("benchmark_route", "legs"),
    ],
)
def test_read_rejects_missing_values(path: tuple[str, ...], anchors_data: dict[str, Any]) -> None:
    section = anchors_data
    for key in path[:-1]:
        section = section[key]
    del section[path[-1]]

    with pytest.raises(LayoutFormatError) as error_info:
        read(anchors_data)

    assert f"{ANCHORS_PATH}.{'.'.join(path)}: missing" == str(error_info.value)


@pytest.mark.parametrize(
    ("path", "message"),
    [
        (("courses", 0, "name"), "courses[0].name: missing"),
        (("courses", 0, "points"), "courses[0].points: missing"),
        (("courses", 0, "points", 1, "name"), "courses[0].points[1].name: missing"),
        (("courses", 0, "points", 1, "position"), "courses[0].points[1].position: missing"),
        (("benchmark_route", "legs", 0, "path"), "benchmark_route.legs[0].path: missing"),
    ],
)
def test_read_rejects_a_missing_list_value(
    path: tuple[str | int, ...], message: str, anchors_data: dict[str, Any]
) -> None:
    section: Any = anchors_data
    for key in path[:-1]:
        section = section[key]
    del section[path[-1]]

    with pytest.raises(LayoutFormatError) as error_info:
        read(anchors_data)

    assert f"{ANCHORS_PATH}.{message}" == str(error_info.value)


def test_write(anchors_data: dict[str, Any], anchors: Anchors) -> None:
    assert anchors_data == AnchorsWriter().write(anchors)


@pytest.mark.parametrize(
    ("leg", "expected"),
    [
        (PathLeg("shelf_loop"), {"path": "shelf_loop"}),
        (PathLeg("shelf_loop", None, False), {"path": "shelf_loop", "direction": "counterclockwise"}),
        (PathLeg("shelf_loop", (1.0, 2.0)), {"path": "shelf_loop", "to": [1.0, 2.0]}),
        (AnchorLeg(("first", "second")), {"anchors": ["first", "second"]}),
    ],
)
def test_write_benchmark_leg(leg: PathLeg | AnchorLeg, expected: dict[str, Any], anchors: Anchors) -> None:
    route = dataclasses.replace(anchors.benchmark_route, legs=(leg,))
    written = AnchorsWriter().write(dataclasses.replace(anchors, benchmark_route=route))

    assert [expected] == written["benchmark_route"]["legs"]


def test_write_then_read_round_trips(anchors: Anchors) -> None:
    assert anchors == read(AnchorsWriter().write(anchors))
