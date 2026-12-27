from typing import Any

import pytest

from quarrygen.constants import LANDSCAPE_MAX_FACE_SLOPE
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Terrace
from quarrygen.services.layout.terrace_section import TerraceReader, TerraceWriter

TERRACE_PATH = "layout.terrace"


def read(data: dict[str, Any]) -> Terrace:
    return TerraceReader().read(LayoutFields(data, TERRACE_PATH))


def test_read(terrace_data: dict[str, Any], terrace: Terrace) -> None:
    assert terrace == read(terrace_data)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("face_slope", 5.8, f"face_slope: must be at most {LANDSCAPE_MAX_FACE_SLOPE}, is 5.8"),
        ("face_slope", 0.0, "face_slope: must be greater than 0, is 0.0"),
        ("face_rounding", -1.0, "face_rounding: must be at least 0, is -1.0"),
        ("face_rounding", 4.0, "face_rounding: must be less than half the narrowest face width (8.00 m), is 4.0"),
        ("bench_heights", [15.0], "bench_heights: must hold 2 numbers, holds 1"),
        ("bench_heights", [15.0, 0.0], "bench_heights: values must be greater than 0, are [15.0, 0.0]"),
        ("bench_heights", [15.0, "12"], "bench_heights[1]: must be a number"),
        ("floor_height", "0", "floor_height: must be a number"),
        ("shelf_width", [], "shelf_width: must be an object"),
    ],
)
def test_read_rejects_bad_values(key: str, value: Any, message: str, terrace_data: dict[str, Any]) -> None:
    terrace_data[key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(terrace_data)

    assert f"{TERRACE_PATH}.{message}" == str(error_info.value)


@pytest.mark.parametrize("key", ["floor_height", "bench_heights", "face_slope", "face_rounding", "shelf_width"])
def test_read_rejects_missing_values(key: str, terrace_data: dict[str, Any]) -> None:
    del terrace_data[key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(terrace_data)

    assert f"{TERRACE_PATH}.{key}: missing" == str(error_info.value)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("max", 11.0, "max: must be at least min (12.0), is 11.0"),
        ("min", 5.0, "min: must be at least twice the face rounding (6.0), is 5.0"),
        ("min", 0.0, "min: must be greater than 0, is 0.0"),
        ("wide_spots", {}, "wide_spots: must be a list"),
    ],
)
def test_read_rejects_bad_shelf_widths(key: str, value: Any, message: str, terrace_data: dict[str, Any]) -> None:
    terrace_data["shelf_width"][key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(terrace_data)

    assert f"{TERRACE_PATH}.shelf_width.{message}" == str(error_info.value)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("spread_degrees", 0.0, "spread_degrees: must be greater than 0, is 0.0"),
        ("angle_degrees", "north", "angle_degrees: must be a number"),
        ("extra_width", -0.5, "extra_width: must be at least 0, is -0.5"),
        ("extra_width", "wide", "extra_width: must be a number"),
        ("extra_width", float("nan"), "extra_width: must be finite"),
        ("extra_width", float("inf"), "extra_width: must be finite"),
    ],
)
def test_read_rejects_bad_wide_spots(key: str, value: Any, message: str, terrace_data: dict[str, Any]) -> None:
    terrace_data["shelf_width"]["wide_spots"][1][key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(terrace_data)

    assert f"{TERRACE_PATH}.shelf_width.wide_spots[1].{message}" == str(error_info.value)


def test_read_takes_no_extra_width_by_default(terrace_data: dict[str, Any]) -> None:
    assert [0.0, 0.0] == [spot.extra_width for spot in read(terrace_data).shelf_width.wide_spots]


@pytest.mark.parametrize("extra_width", [0.0, 6.5])
def test_an_extra_width_round_trips(extra_width: float, terrace_data: dict[str, Any]) -> None:
    terrace_data["shelf_width"]["wide_spots"][0]["extra_width"] = extra_width
    terrace = read(terrace_data)

    assert extra_width == terrace.shelf_width.wide_spots[0].extra_width
    assert terrace == read(TerraceWriter().write(terrace))


def test_read_measures_the_rounding_against_the_narrower_face(terrace_data: dict[str, Any]) -> None:
    terrace_data["bench_heights"] = [6.0, 15.0]
    terrace_data["face_rounding"] = 2.0
    terrace_data["shelf_width"]["min"] = 12.0

    with pytest.raises(LayoutFormatError) as error_info:
        read(terrace_data)

    assert f"{TERRACE_PATH}.face_rounding" == error_info.value.field_path


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("face_rounding", 0.0),
        ("face_rounding", 3.99),
        ("floor_height", -20.0),
    ],
)
def test_read_accepts_values_at_the_limits(key: str, value: float, terrace_data: dict[str, Any]) -> None:
    terrace_data[key] = value

    assert value == getattr(read(terrace_data), key)


def test_read_accepts_the_landscape_maximum_face_slope(terrace_data: dict[str, Any]) -> None:
    terrace_data["face_slope"] = LANDSCAPE_MAX_FACE_SLOPE
    terrace_data["face_rounding"] = 1.0

    assert LANDSCAPE_MAX_FACE_SLOPE == read(terrace_data).face_slope


def test_read_accepts_an_equal_minimum_and_maximum_shelf_width(terrace_data: dict[str, Any]) -> None:
    terrace_data["shelf_width"]["max"] = terrace_data["shelf_width"]["min"]

    shelf_width = read(terrace_data).shelf_width

    assert shelf_width.min_width == shelf_width.max_width


def test_read_accepts_no_wide_spots(terrace_data: dict[str, Any]) -> None:
    terrace_data["shelf_width"]["wide_spots"] = []

    assert () == read(terrace_data).shelf_width.wide_spots


def test_write(terrace_data: dict[str, Any], terrace: Terrace) -> None:
    assert terrace_data == TerraceWriter().write(terrace)


def test_write_then_read_round_trips(terrace: Terrace) -> None:
    assert terrace == read(TerraceWriter().write(terrace))
