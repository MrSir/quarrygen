import dataclasses
from typing import Any

import pytest

from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import RockGarden
from quarrygen.services.layout.rock_garden_section import RockGardenReader, RockGardenWriter
from tests.boulder_support import boulder_data, boulder_fill
from tests.constants.boulders import BOULDER_DATA
from tests.constants.features import ROCK_GARDEN_DATA

GARDEN_PATH = "layout.features.rock_garden"
GARDEN = RockGarden((30.0, 20.0), 20.0, 10.0, 30.0, 0.5, 2.0, "Rock")


def read(**overrides: Any) -> RockGarden:
    return RockGardenReader().read(LayoutFields({**ROCK_GARDEN_DATA, **overrides}, GARDEN_PATH))


def test_read() -> None:
    assert GARDEN == read()


@pytest.mark.parametrize(
    "overrides",
    [
        {"length": 4.0, "side_width": 1.0},
        {"length": 100.0},
        {"width": 4.0, "side_width": 1.0},
        {"width": 100.0},
        {"depth": 0.1},
        {"depth": 3.0},
        {"angle_degrees": -180.0},
        {"angle_degrees": 180.0},
        {"side_width": 1.0},
        {"side_width": 4.999999},
        {"length": 6.0, "side_width": 2.999999},
        {"length": 100.0, "width": 100.0, "side_width": 49.999999},
    ],
)
def test_read_accepts_the_edges_of_each_range(overrides: dict[str, Any]) -> None:
    garden = read(**overrides)

    assert list(overrides.values()) == [getattr(garden, key) for key in overrides]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("length", 3.999999),
        ("length", 100.000001),
        ("length", 0.0),
        ("length", -20.0),
        ("width", 3.999999),
        ("width", 100.000001),
        ("width", 0.0),
        ("width", -10.0),
        ("depth", 0.099999),
        ("depth", 3.000001),
        ("depth", 0.0),
        ("depth", -0.5),
        ("angle_degrees", -180.000001),
        ("angle_degrees", 180.000001),
        ("side_width", 0.999999),
        ("side_width", 0.0),
        ("side_width", -2.0),
        ("side_width", 5.0),
        ("side_width", 50.0),
    ],
)
def test_read_rejects_a_value_outside_its_range(field: str, value: float) -> None:
    with pytest.raises(LayoutFormatError, match=rf"^layout\.features\.rock_garden\.{field}: must be"):
        read(**{field: value})


def test_read_limits_the_side_width_by_the_length_when_it_is_the_shorter_side() -> None:
    with pytest.raises(LayoutFormatError, match=r"rock_garden\.side_width: must be"):
        read(length=6.0, side_width=3.0)


@pytest.mark.parametrize("field", ["length", "width", "depth", "angle_degrees", "side_width"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), "2", True, None])
def test_read_rejects_a_value_that_is_no_finite_number(field: str, value: object) -> None:
    with pytest.raises(LayoutFormatError, match=rf"^layout\.features\.rock_garden\.{field}: "):
        read(**{field: value})


@pytest.mark.parametrize("value", [[1.0], [1.0, 2.0, 3.0], [float("nan"), 1.0], [1.0, float("inf")], "here", None])
def test_read_rejects_a_bad_centre(value: object) -> None:
    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden\.centre"):
        read(centre=value)


@pytest.mark.parametrize("value", ["", 3, None])
def test_read_rejects_a_bad_surface(value: object) -> None:
    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden\.surface: "):
        read(surface=value)


@pytest.mark.parametrize("field", list(ROCK_GARDEN_DATA))
def test_read_rejects_a_missing_value(field: str) -> None:
    data = {key: value for key, value in ROCK_GARDEN_DATA.items() if key != field}

    with pytest.raises(LayoutFormatError, match=rf"^layout\.features\.rock_garden\.{field}: missing"):
        RockGardenReader().read(LayoutFields(data, GARDEN_PATH))


def test_read_takes_the_boulders_with_the_depth_of_the_ditch() -> None:
    garden = read(depth=1.5, boulders=boulder_data(top=[-1.5, 0.2]))

    assert boulder_fill(top=[-1.5, 0.2]) == garden.boulders


def test_read_rejects_a_top_below_the_ditch() -> None:
    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden\.boulders\.top: "):
        read(depth=0.4, boulders=boulder_data(top=[-0.5, 0.2]))


@pytest.mark.parametrize("value", [None, [], 1.0])
def test_read_rejects_boulders_that_are_no_object(value: object) -> None:
    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden\.boulders: must be an object"):
        read(boulders=value)


def test_write_puts_in_the_boulders() -> None:
    garden = dataclasses.replace(GARDEN, boulders=boulder_fill())

    assert {**ROCK_GARDEN_DATA, "boulders": BOULDER_DATA} == RockGardenWriter().write(garden)


def test_write() -> None:
    assert ROCK_GARDEN_DATA == RockGardenWriter().write(GARDEN)
