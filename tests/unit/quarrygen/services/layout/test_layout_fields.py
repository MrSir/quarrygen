import math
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


@pytest.mark.parametrize(("key", "expected"), [("map", True), ("terrace", False)])
def test_has(key: str, expected: bool) -> None:
    assert expected is LayoutFields({"map": {}}, LAYOUT_ROOT_NAME).has(key)


def test_has_rejects_a_non_object() -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields([], LAYOUT_ROOT_NAME).has("map")

    assert "layout: must be an object" == str(error_info.value)


def test_sections() -> None:
    sections = LayoutFields({"spots": [{"a": 1}, {"a": 2}]}, LAYOUT_ROOT_NAME).sections("spots")

    assert [("layout.spots[0]", 1), ("layout.spots[1]", 2)] == [
        (section.path, section.integer("a")) for section in sections
    ]


def test_sections_of_an_empty_list() -> None:
    assert () == LayoutFields({"spots": []}, LAYOUT_ROOT_NAME).sections("spots")


@pytest.mark.parametrize(("value", "problem"), [({}, "missing"), ({"spots": {}}, "must be a list")])
def test_sections_errors(value: Any, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields(value, LAYOUT_ROOT_NAME).sections("spots")

    assert f"layout.spots: {problem}" == str(error_info.value)


def test_sections_reject_a_non_object_item() -> None:
    sections = LayoutFields({"spots": [3]}, LAYOUT_ROOT_NAME).sections("spots")

    with pytest.raises(LayoutFormatError) as error_info:
        sections[0].number("a")

    assert "layout.spots[0]: must be an object" == str(error_info.value)


@pytest.mark.parametrize(("value", "expected"), [(3, 3.0), (-2.5, -2.5), (0, 0.0)])
def test_number(value: float, expected: float) -> None:
    result = LayoutFields({"height": value}, LAYOUT_ROOT_NAME).number("height")

    assert (expected, float) == (result, type(result))


@pytest.mark.parametrize(
    ("value", "problem"),
    [({}, "missing"), ({"height": "1"}, "must be a number"), ({"height": True}, "must be a number")],
)
def test_number_errors(value: Any, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields(value, LAYOUT_ROOT_NAME).number("height")

    assert f"layout.height: {problem}" == str(error_info.value)


def test_positive_number() -> None:
    assert 0.5 == LayoutFields({"slope": 0.5}, LAYOUT_ROOT_NAME).positive_number("slope")


@pytest.mark.parametrize("value", [0, -1.5])
def test_positive_number_rejects_zero_and_below(value: float) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"slope": value}, LAYOUT_ROOT_NAME).positive_number("slope")

    assert f"layout.slope: must be greater than 0, is {float(value)}" == str(error_info.value)


@pytest.mark.parametrize("value", [0, 2.5])
def test_non_negative_number(value: float) -> None:
    assert value == LayoutFields({"grade": value}, LAYOUT_ROOT_NAME).non_negative_number("grade")


def test_non_negative_number_rejects_below_zero() -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"grade": -0.25}, LAYOUT_ROOT_NAME).non_negative_number("grade")

    assert "layout.grade: must be at least 0, is -0.25" == str(error_info.value)


@pytest.mark.parametrize("value", [2, 5, 9])
def test_bounded_integer(value: int) -> None:
    assert value == LayoutFields({"seed": value}, LAYOUT_ROOT_NAME).bounded_integer("seed", 2, 9)


@pytest.mark.parametrize(
    ("value", "problem"),
    [(1, "must be between 2 and 9, is 1"), (10, "must be between 2 and 9, is 10"), (2.0, "must be a whole number")],
)
def test_bounded_integer_errors(value: Any, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"seed": value}, LAYOUT_ROOT_NAME).bounded_integer("seed", 2, 9)

    assert f"layout.seed: {problem}" == str(error_info.value)


@pytest.mark.parametrize(("value", "expected"), [([0.2, 1], (0.2, 1.0)), ([-3, 0], (-3.0, 0.0))])
def test_pair(value: list[float], expected: tuple[float, float]) -> None:
    assert expected == LayoutFields({"direction": value}, LAYOUT_ROOT_NAME).pair("direction")


@pytest.mark.parametrize(
    ("value", "field_path", "problem"),
    [
        ([1, 2, 3], "layout.direction", "must be a list of 2 numbers"),
        ([1, "2"], "layout.direction[1]", "must be a number"),
        ({"x": 1}, "layout.direction", "must be a list"),
    ],
)
def test_pair_errors(value: Any, field_path: str, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"direction": value}, LAYOUT_ROOT_NAME).pair("direction")

    assert f"{field_path}: {problem}" == str(error_info.value)


def test_positive_numbers() -> None:
    assert (15.0, 12.5) == LayoutFields({"benches": [15, 12.5]}, LAYOUT_ROOT_NAME).positive_numbers("benches", 2)


@pytest.mark.parametrize(
    ("value", "field_path", "problem"),
    [
        ([15], "layout.benches", "must hold 2 numbers, holds 1"),
        ([15, 12, 9], "layout.benches", "must hold 2 numbers, holds 3"),
        ([15, None], "layout.benches[1]", "must be a number"),
        ([-1, 12], "layout.benches", "values must be greater than 0, are [-1.0, 12.0]"),
        ({"a": 1}, "layout.benches", "must be a list"),
    ],
)
def test_positive_numbers_errors(value: Any, field_path: str, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"benches": value}, LAYOUT_ROOT_NAME).positive_numbers("benches", 2)

    assert f"{field_path}: {problem}" == str(error_info.value)


def test_text() -> None:
    assert "Gravel" == LayoutFields({"surface": "Gravel"}, LAYOUT_ROOT_NAME).text("surface")


@pytest.mark.parametrize(
    ("value", "problem"),
    [
        ({}, "missing"),
        ({"surface": ""}, "must not be empty"),
        ({"surface": 3}, "must be a string"),
        ({"surface": ["Gravel"]}, "must be a string"),
    ],
)
def test_text_errors(value: Any, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields(value, LAYOUT_ROOT_NAME).text("surface")

    assert f"layout.surface: {problem}" == str(error_info.value)


def test_texts() -> None:
    assert ("Grass", "Rock") == LayoutFields({"names": ["Grass", "Rock"]}, LAYOUT_ROOT_NAME).texts("names")


@pytest.mark.parametrize(
    ("value", "field_path", "problem"),
    [
        ({}, "layout.names", "missing"),
        ({"names": []}, "layout.names", "must not be empty"),
        ({"names": "Grass"}, "layout.names", "must be a list"),
        ({"names": ["Grass", ""]}, "layout.names[1]", "must be a non-empty string"),
        ({"names": [3]}, "layout.names[0]", "must be a non-empty string"),
        ({"names": ["Grass", None]}, "layout.names[1]", "must be a non-empty string"),
    ],
)
def test_texts_errors(value: Any, field_path: str, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields(value, LAYOUT_ROOT_NAME).texts("names")

    assert f"{field_path}: {problem}" == str(error_info.value)


@pytest.mark.parametrize("names", [(), ("a",), ("a", "b", "c")])
def test_check_unique_accepts_distinct_names(names: tuple[str, ...]) -> None:
    LayoutFields({}, LAYOUT_ROOT_NAME).check_unique("lanes", names)


def test_check_unique_rejects_a_repeated_name() -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({}, LAYOUT_ROOT_NAME).check_unique("lanes", ("a", "b", "a"))

    assert "layout.lanes: names must be unique, are ['a', 'b', 'a']" == str(error_info.value)


@pytest.mark.parametrize("value", ["up", "down"])
def test_choice(value: str) -> None:
    assert value == LayoutFields({"way": value}, LAYOUT_ROOT_NAME).choice("way", ("up", "down"))


@pytest.mark.parametrize(
    ("value", "problem"),
    [
        ({"way": "left"}, "must be one of ['up', 'down'], is 'left'"),
        ({"way": "Up"}, "must be one of ['up', 'down'], is 'Up'"),
        ({"way": ""}, "must not be empty"),
        ({"way": 1}, "must be a string"),
        ({}, "missing"),
    ],
)
def test_choice_errors(value: Any, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields(value, LAYOUT_ROOT_NAME).choice("way", ("up", "down"))

    assert f"layout.way: {problem}" == str(error_info.value)


@pytest.mark.parametrize("value", [0.01, 0.5, 0.99])
def test_number_strictly_between(value: float) -> None:
    assert value == LayoutFields({"grade": value}, LAYOUT_ROOT_NAME).number_strictly_between("grade", 0.0, 1.0)


@pytest.mark.parametrize(
    ("value", "problem"),
    [
        (0, "must be greater than 0.0 and less than 1.0, is 0.0"),
        (1, "must be greater than 0.0 and less than 1.0, is 1.0"),
        (-0.5, "must be greater than 0.0 and less than 1.0, is -0.5"),
        ("0.5", "must be a number"),
    ],
)
def test_number_strictly_between_errors(value: Any, problem: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutFields({"grade": value}, LAYOUT_ROOT_NAME).number_strictly_between("grade", 0.0, 1.0)

    assert f"layout.grade: {problem}" == str(error_info.value)


@pytest.mark.parametrize("method", ["optional_number", "optional_non_negative_number"])
def test_optional_numbers_take_the_default_only_when_the_key_is_missing(method: str) -> None:
    fields = LayoutFields({"present": 0}, "layout")

    assert (0.0, 7.0) == (getattr(fields, method)("present", 7.0), getattr(fields, method)("absent", 7.0))


@pytest.mark.parametrize(
    ("method", "value", "message"),
    [
        ("optional_number", None, "layout.key: must be a number"),
        ("optional_number", math.inf, "layout.key: must be finite"),
        ("optional_non_negative_number", -0.1, "layout.key: must be at least 0, is -0.1"),
        ("optional_non_negative_number", math.nan, "layout.key: must be finite"),
    ],
)
def test_optional_numbers_reject_bad_values(method: str, value: Any, message: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        getattr(LayoutFields({"key": value}, "layout"), method)("key", 1.0)

    assert message == str(error_info.value)
