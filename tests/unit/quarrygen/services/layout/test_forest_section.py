from typing import Any

import pytest

from quarrygen.services.layout.forest_section import ForestReader, ForestWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Forest
from tests.constants.build import VIEWPOINT_FIELDS

FOREST_PATH = "layout.forest"


def read(data: dict[str, Any]) -> Forest:
    return ForestReader().read(LayoutFields(data, FOREST_PATH))


def set_value(data: dict[str, Any], path: tuple[str | int, ...], value: Any) -> None:
    section: Any = data
    for key in path[:-1]:
        section = section[key]
    section[path[-1]] = value


def test_read(forest_data: dict[str, Any], forest: Forest) -> None:
    assert forest == read(forest_data)


def test_read_accepts_no_viewpoints(forest_data: dict[str, Any]) -> None:
    forest_data["viewpoints"] = []

    assert () == read(forest_data).viewpoints


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("road_clearance",), 0.0),
        (("trail", "clearance"), 0.0),
        (("viewpoints", 0, "fence_offset"), -2.0),
        (("viewpoints", 0, "sign_offset"), -1.8),
    ],
)
def test_read_accepts_edge_values(path: tuple[str | int, ...], value: float, forest_data: dict[str, Any]) -> None:
    set_value(forest_data, path, value)
    found: Any = read(forest_data)
    for key in path:
        found = found[key] if isinstance(key, int) else getattr(found, key)

    assert value == found


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("road_clearance",), -1.0, "road_clearance: must be at least 0, is -1.0"),
        (("band_width",), 0.0, "band_width: must be greater than 0, is 0.0"),
        (("band_width",), -5.0, "band_width: must be greater than 0, is -5.0"),
        (("band_width",), float("nan"), "band_width: must be finite"),
        (("band_width",), float("inf"), "band_width: must be finite"),
        (("band_width",), "wide", "band_width: must be a number"),
        (("trail", "width"), 0.0, "trail.width: must be greater than 0, is 0.0"),
        (("trail", "clearance"), -0.5, "trail.clearance: must be at least 0, is -0.5"),
        (("trail", "points"), [[1.0, 2.0]], "trail.points: needs at least 2 points, has 1"),
        (("trail", "points"), [[1.0, 2.0], [3.0]], "trail.points[1]: must be a list of 2 numbers"),
        (("trail",), [], "trail: must be an object"),
        (("trail", "surface"), "", "trail.surface: must not be empty"),
        (("trail", "max_grade"), 0.0, "trail.max_grade: must be greater than 0.0 and less than 1.0, is 0.0"),
        (("trail", "max_grade"), 1.0, "trail.max_grade: must be greater than 0.0 and less than 1.0, is 1.0"),
        (("trail", "max_grade"), float("nan"), "trail.max_grade: must be finite"),
        (("trail", "blend"), 0.0, "trail.blend: must be greater than 0, is 0.0"),
        (("trail", "blend"), float("inf"), "trail.blend: must be finite"),
        (("viewpoints",), {}, "viewpoints: must be a list"),
        (("viewpoints", 1, "sign_distance"), 0.0, "viewpoints[1].sign_distance: must be greater than 0, is 0.0"),
        (("viewpoints", 1, "sign_offset"), "left", "viewpoints[1].sign_offset: must be a number"),
        (("viewpoints", 1, "name"), "", "viewpoints[1].name: must not be empty"),
        (("viewpoints", 1, "angle_degrees"), None, "viewpoints[1].angle_degrees: must be a number"),
        (("viewpoints", 1, "radius"), 0.0, "viewpoints[1].radius: must be greater than 0, is 0.0"),
        (("viewpoints", 1, "fence_length"), 0.0, "viewpoints[1].fence_length: must be greater than 0, is 0.0"),
        (("viewpoints", 1, "fence_offset"), "back", "viewpoints[1].fence_offset: must be a number"),
        (
            ("viewpoints", 1, "name"),
            "west_viewpoint",
            "viewpoints: names must be unique, are ['west_viewpoint', 'west_viewpoint']",
        ),
    ],
)
def test_read_rejects_bad_values(
    path: tuple[str | int, ...], value: Any, message: str, forest_data: dict[str, Any]
) -> None:
    set_value(forest_data, path, value)

    with pytest.raises(LayoutFormatError) as error_info:
        read(forest_data)

    assert f"{FOREST_PATH}.{message}" == str(error_info.value)


@pytest.mark.parametrize(
    "path",
    [
        ("road_clearance",),
        ("trail",),
        ("viewpoints",),
        ("trail", "width"),
        ("trail", "clearance"),
        ("trail", "points"),
        ("trail", "surface"),
        ("trail", "max_grade"),
        ("trail", "blend"),
    ],
)
def test_read_rejects_missing_values(path: tuple[str, ...], forest_data: dict[str, Any]) -> None:
    section = forest_data
    for key in path[:-1]:
        section = section[key]
    del section[path[-1]]

    with pytest.raises(LayoutFormatError) as error_info:
        read(forest_data)

    assert f"{FOREST_PATH}.{'.'.join(path)}: missing" == str(error_info.value)


@pytest.mark.parametrize("key", VIEWPOINT_FIELDS)
def test_read_rejects_a_viewpoint_missing_a_value(key: str, forest_data: dict[str, Any]) -> None:
    del forest_data["viewpoints"][0][key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(forest_data)

    assert f"{FOREST_PATH}.viewpoints[0].{key}: missing" == str(error_info.value)


def test_write(forest_data: dict[str, Any], forest: Forest) -> None:
    assert forest_data == ForestWriter().write(forest)


def test_write_then_read_round_trips(forest: Forest) -> None:
    assert forest == read(ForestWriter().write(forest))
