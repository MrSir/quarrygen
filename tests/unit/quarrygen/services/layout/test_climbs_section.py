from typing import Any

import pytest

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.layout.climbs_section import ClimbsReader, ClimbsWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Climbs

CLIMBS_PATH = "layout.climbs"


def read(data: dict[str, Any]) -> Climbs:
    return ClimbsReader().read(LayoutFields(data, CLIMBS_PATH))


def test_read(climbs_data: dict[str, Any], climbs: Climbs) -> None:
    assert climbs == read(climbs_data)


def test_read_sorts_the_faces_upper_first(climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"][0]["faces"].reverse()

    assert [UPPER_FACE_INDEX, LOWER_FACE_INDEX] == [face.face for face in read(climbs_data).lanes[0].faces]


@pytest.mark.parametrize(("key", "value"), [("run_out", 0.0), ("run_in", 0.0), ("angle_degrees", -170.0)])
def test_read_accepts_edge_values(key: str, value: float, climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"][0][key] = value

    assert value == getattr(read(climbs_data).lanes[0], key)


def test_read_accepts_a_negative_foot_offset(climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"][1]["faces"][0]["foot_offset"] = -2.0

    assert -2.0 == read(climbs_data).lanes[1].faces[0].foot_offset


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("grade", 0.0, "grade: must be greater than 0.0 and less than 1.0, is 0.0"),
        ("grade", 1.0, "grade: must be greater than 0.0 and less than 1.0, is 1.0"),
        ("width", 0.0, "width: must be greater than 0, is 0.0"),
        ("blend", 0.0, "blend: must be greater than 0, is 0.0"),
        ("run_out", -1.0, "run_out: must be at least 0, is -1.0"),
        ("run_in", -1.0, "run_in: must be at least 0, is -1.0"),
        ("name", "", "name: must not be empty"),
        ("surface", "", "surface: must not be empty"),
        ("angle_degrees", "north", "angle_degrees: must be a number"),
        ("foot_radius", -1.0, "foot_radius: must be at least 0, is -1.0"),
        ("crest_radius", -1.0, "crest_radius: must be at least 0, is -1.0"),
        ("foot_radius", float("nan"), "foot_radius: must be finite"),
        ("crest_radius", float("inf"), "crest_radius: must be finite"),
        ("bank_slope", 0.0, "bank_slope: must be greater than 0, is 0.0"),
        ("bank_slope", None, "bank_slope: must be a number"),
        ("faces", [], "faces: needs at least 1 face"),
        ("faces", {}, "faces: must be a list"),
    ],
)
def test_read_rejects_bad_lane_values(key: str, value: Any, message: str, climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"][0][key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes[0].{message}" == str(error_info.value)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("face", "middle", "face: must be one of ['upper', 'lower'], is 'middle'"),
        ("foot_offset", "far", "foot_offset: must be a number"),
    ],
)
def test_read_rejects_bad_face_values(key: str, value: Any, message: str, climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"][0]["faces"][1][key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes[0].faces[1].{message}" == str(error_info.value)


def test_read_rejects_a_face_listed_twice(climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"][0]["faces"][1]["face"] = "upper"

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes[0].faces: names must be unique, are ['upper', 'upper']" == str(error_info.value)


def test_read_rejects_no_lanes(climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"] = []

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes: needs at least 1 lane" == str(error_info.value)


def test_read_rejects_repeated_lane_names(climbs_data: dict[str, Any]) -> None:
    climbs_data["lanes"][1]["name"] = climbs_data["lanes"][0]["name"]

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes: names must be unique, are ['main_climb', 'main_climb']" == str(error_info.value)


@pytest.mark.parametrize(
    "key", ["name", "angle_degrees", "faces", "grade", "width", "blend", "run_out", "run_in", "surface"]
)
def test_read_rejects_a_lane_missing_a_value(key: str, climbs_data: dict[str, Any]) -> None:
    del climbs_data["lanes"][1][key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes[1].{key}: missing" == str(error_info.value)


@pytest.mark.parametrize("key", ["face", "foot_offset"])
def test_read_rejects_a_face_missing_a_value(key: str, climbs_data: dict[str, Any]) -> None:
    del climbs_data["lanes"][1]["faces"][0][key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes[1].faces[0].{key}: missing" == str(error_info.value)


def test_read_rejects_missing_lanes(climbs_data: dict[str, Any]) -> None:
    del climbs_data["lanes"]

    with pytest.raises(LayoutFormatError) as error_info:
        read(climbs_data)

    assert f"{CLIMBS_PATH}.lanes: missing" == str(error_info.value)


def test_read_takes_straight_unbanked_lanes_by_default(climbs_data: dict[str, Any]) -> None:
    lane = read(climbs_data).lanes[0]

    assert (0.0, 0.0, None) == (lane.foot_radius, lane.crest_radius, lane.bank_slope)


@pytest.mark.parametrize("values", [(30.0, 11.0, 0.9), (0.0, 11.0, 0.9), (30.0, 0.0, 0.9)])
def test_the_radii_and_the_bank_slope_round_trip(
    values: tuple[float, float, float], climbs_data: dict[str, Any]
) -> None:
    climbs_data["lanes"][0].update(zip(("foot_radius", "crest_radius", "bank_slope"), values, strict=True))
    climbs = read(climbs_data)
    lane = climbs.lanes[0]

    assert values == (lane.foot_radius, lane.crest_radius, lane.bank_slope)
    assert climbs == read(ClimbsWriter().write(climbs))


def test_write(climbs_data: dict[str, Any], climbs: Climbs) -> None:
    assert climbs_data == ClimbsWriter().write(climbs)


def test_write_then_read_round_trips(climbs: Climbs) -> None:
    assert climbs == read(ClimbsWriter().write(climbs))
