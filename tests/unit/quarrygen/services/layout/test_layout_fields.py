from typing import Any

import pytest

from quarrygen.constants import LAYOUT_ROOT_NAME
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError


def test_layout_format_error_message_and_field_path() -> None:
    error = LayoutFormatError("layout.map", "missing")

    assert "layout.map: missing" == str(error)
    assert "layout.map" == error.field_path


def test_path() -> None:
    assert LAYOUT_ROOT_NAME == LayoutFields({}, LAYOUT_ROOT_NAME).path


def test_child_path() -> None:
    assert "layout.map" == LayoutFields({}, LAYOUT_ROOT_NAME).child_path("map")


def test_section() -> None:
    section = LayoutFields({"map": {"size": 1}}, LAYOUT_ROOT_NAME).section("map")

    assert "layout.map" == section.path
    assert 1 == section.integer("size")


@pytest.mark.parametrize(
    ("value", "field_path", "problem"),
    [
        ({}, "layout.map", "missing"),
        ({"map": []}, "layout.map", "must be an object"),
        ([], "layout", "must be an object"),
    ],
)
def test_section_errors(value: Any, field_path: str, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields(value, LAYOUT_ROOT_NAME).section("map")

    assert field_path == error_info.value.field_path
    assert f"{field_path}: {problem}" == str(error_info.value)


def test_integer() -> None:
    assert 3 == LayoutFields({"count": 3}, LAYOUT_ROOT_NAME).integer("count")


@pytest.mark.parametrize("value", [True, 1.5, "1", None])
def test_integer_rejects_non_whole_numbers(value: Any) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"count": value}, LAYOUT_ROOT_NAME).integer("count")

    assert "layout.count: must be a whole number" == str(error_info.value)


@pytest.mark.parametrize(("value", "expected"), [([3, 4.5], (3.0, 4.5)), ([0.25, 1], (0.25, 1.0))])
def test_positive_pair(value: list[float], expected: tuple[float, float]) -> None:
    assert expected == LayoutFields({"size": value}, LAYOUT_ROOT_NAME).positive_pair("size")


@pytest.mark.parametrize(
    ("value", "field_path", "problem"),
    [
        ([0, 1], "layout.size", "values must be greater than 0, are [0.0, 1.0]"),
        ([1, -2], "layout.size", "values must be greater than 0, are [1.0, -2.0]"),
        ([1, 2, 3], "layout.size", "must be a list of 2 numbers"),
        ([1], "layout.size", "must be a list of 2 numbers"),
        (["1", 2], "layout.size[0]", "must be a number"),
        ([1, False], "layout.size[1]", "must be a number"),
        ({"x": 1}, "layout.size", "must be a list"),
    ],
)
def test_positive_pair_errors(value: Any, field_path: str, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"size": value}, LAYOUT_ROOT_NAME).positive_pair("size")

    assert f"{field_path}: {problem}" == str(error_info.value)


def test_points() -> None:
    fields = LayoutFields({"points": [[0, 1], [2.5, 3], [4, -5]]}, LAYOUT_ROOT_NAME)

    assert ((0.0, 1.0), (2.5, 3.0), (4.0, -5.0)) == fields.points("points", 3)


@pytest.mark.parametrize(
    ("value", "field_path", "problem"),
    [
        ([[0, 1], [2, 3]], "layout.points", "needs at least 3 points, has 2"),
        ([[0, 1], [2, 3], [4]], "layout.points[2]", "must be a list of 2 numbers"),
        ([[0, 1], "a", [4, 5]], "layout.points[1]", "must be a list of 2 numbers"),
        ([[0, 1], [2, 3], [4, None]], "layout.points[2][1]", "must be a number"),
        ("points", "layout.points", "must be a list"),
    ],
)
def test_points_errors(value: Any, field_path: str, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"points": value}, LAYOUT_ROOT_NAME).points("points", 3)

    assert f"{field_path}: {problem}" == str(error_info.value)
