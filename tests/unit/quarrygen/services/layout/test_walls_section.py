import copy
from typing import Any

import pytest

from quarrygen.constants import LOWER_FACE_INDEX
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    BlastedWall,
    QuarryWalls,
    SawnWall,
    WallZone,
    WeatheredWall,
)
from quarrygen.services.layout.walls_section import WallsReader, WallsWriter
from tests.constants.walls import (
    WALL_ACCEPTED_TUCKS,
    WALL_DATA,
    WALL_FEATURE_SIZES,
    WALL_LIMIT_STEP,
    WALL_NUMBER_LIMITS,
    WALL_THIN_TUCKS,
    WALLS_PATH,
)


def read(data: dict[str, Any]) -> QuarryWalls:
    return WallsReader().read(LayoutFields(data, WALLS_PATH))


def changed(path: tuple[str | int, ...], value: Any) -> dict[str, Any]:
    data = copy.deepcopy(WALL_DATA)
    section: Any = data
    for key in path[:-1]:
        section = section[key]
    section[path[-1]] = value
    return data


def test_read() -> None:
    expected = QuarryWalls(
        7,
        30.0,
        0.5,
        0.3,
        2.5,
        1.0,
        0.2,
        0.8,
        0.7,
        2.0,
        1.0,
        6.0,
        1.0,
        (6000, 2000, 800, 250),
        1.0,
        BlastedWall(1.5, 1.9, 4.5),
        SawnWall(3.0, 6.0),
        WeatheredWall(4.0),
        36.0,
        (WallZone("sawn", LOWER_FACE_INDEX, 0.0, 60.0), WallZone("weathered", LOWER_FACE_INDEX, 180.0, 40.0)),
    )

    assert expected == read(WALL_DATA)


def test_write_then_read_round_trips() -> None:
    assert WALL_DATA == WallsWriter().write(read(WALL_DATA))


@pytest.mark.parametrize(("key", "lowest", "highest"), WALL_NUMBER_LIMITS)
def test_read_takes_a_number_up_to_its_limits(key: str, lowest: float, highest: float) -> None:
    assert [lowest, highest] == [getattr(read(changed((key,), value)), key) for value in (lowest, highest)]


@pytest.mark.parametrize(("key", "lowest", "highest"), WALL_NUMBER_LIMITS)
def test_read_rejects_a_number_past_its_limits(key: str, lowest: float, highest: float) -> None:
    floor = min(lowest, 0.1) if key == "back_depth" else lowest

    for value in (floor - WALL_LIMIT_STEP, highest + WALL_LIMIT_STEP):
        with pytest.raises(LayoutFormatError, match=rf"^layout\.walls\.{key}: must be between"):
            read(changed((key,), value))


@pytest.mark.parametrize(("back_depth", "end_tuck"), WALL_ACCEPTED_TUCKS)
def test_read_takes_an_end_tuck_that_leaves_a_tenth_of_a_metre_of_rock(back_depth: float, end_tuck: float) -> None:
    assert end_tuck == read({**WALL_DATA, "back_depth": back_depth, "end_tuck": end_tuck}).end_tuck


@pytest.mark.parametrize(("back_depth", "end_tuck"), WALL_THIN_TUCKS)
def test_read_rejects_an_end_tuck_that_leaves_a_paper_thin_end(back_depth: float, end_tuck: float) -> None:
    with pytest.raises(LayoutFormatError, match=r"^layout\.walls\.end_tuck: must leave 0\.1 m of rock in front of"):
        read({**WALL_DATA, "back_depth": back_depth, "end_tuck": end_tuck})


@pytest.mark.parametrize("value", [0.19, 30.01, -1.0, 0.0])
@pytest.mark.parametrize("path", WALL_FEATURE_SIZES)
def test_read_rejects_a_feature_size_out_of_range(path: tuple[str, str], value: float) -> None:
    with pytest.raises(LayoutFormatError, match=rf"^layout\.walls\.{path[0]}\.{path[1]}: must be between"):
        read(changed(path, value))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), "1", None, True, 10**400])
@pytest.mark.parametrize(
    "path",
    [*((limit[0],) for limit in WALL_NUMBER_LIMITS), *WALL_FEATURE_SIZES, ("depth",), ("end_tuck",)],
)
def test_read_rejects_a_value_that_is_no_finite_number(path: tuple[str, ...], value: Any) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        read(changed(path, value))

    assert ".".join((WALLS_PATH, *path)) == error_info.value.field_path


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("seed",), 1.5, "seed: must be a whole number"),
        (("depth",), 0.0, "depth: must be greater than 0, is 0.0"),
        (("depth",), 3.5, "depth: must be at most 3.0, is 3.5"),
        (("end_tuck",), 2.5, "end_tuck: must be below back_depth 2.5, is 2.5"),
        (("triangles",), [4000, 1000, 250], "triangles: must hold 4 numbers, holds 3"),
        (("triangles",), [4000, 4000, 1000, 250], "triangles: must fall, are [4000, 4000, 1000, 250]"),
        (("triangles",), [2000000, 3, 2, 1], "triangles: must be at most 1000000, are [2000000, 3, 2, 1]"),
        (("triangles",), [4, 3, 2, 0], "triangles: values must be greater than 0, are [4.0, 3.0, 2.0, 0.0]"),
        (("style_zones", 0, "style"), "blasted", "style_zones[0].style: must be one of ['sawn', 'weathered']"),
        (("style_zones", 1, "face"), "middle", "style_zones[1].face: must be one of ['upper', 'lower']"),
        (("style_zones", 0, "length"), -1.0, "style_zones[0].length: must be between 0.0 and 10000.0, is -1.0"),
        (("style_zones",), {}, "style_zones: must be a list"),
    ],
)
def test_read_rejects_bad_values(path: tuple[str | int, ...], value: Any, message: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        read(changed(path, value))

    assert str(error_info.value).startswith(f"{WALLS_PATH}.{message}") is True


@pytest.mark.parametrize("key", WALL_DATA)
def test_read_rejects_a_missing_value(key: str) -> None:
    with pytest.raises(LayoutFormatError, match=rf"^layout\.walls\.{key}: missing$"):
        read({name: value for name, value in WALL_DATA.items() if name != key})
