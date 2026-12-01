from typing import Any

import pytest

from quarrygen.services.layout.hillside_section import HillsideReader, HillsideWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Hillside

HILLSIDE_PATH = "layout.hillside"


def read(data: dict[str, Any]) -> Hillside:
    return HillsideReader().read(LayoutFields(data, HILLSIDE_PATH))


def test_read(hillside_data: dict[str, Any], hillside: Hillside) -> None:
    assert hillside == read(hillside_data)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("uphill_direction", [0.0, 0.0], "uphill_direction: must not be zero"),
        ("uphill_direction", [1.0], "uphill_direction: must be a list of 2 numbers"),
        ("uphill_direction", "north", "uphill_direction: must be a list"),
        ("grade", -0.01, "grade: must be at least 0, is -0.01"),
        ("grade", None, "grade: must be a number"),
    ],
)
def test_read_rejects_bad_values(key: str, value: Any, message: str, hillside_data: dict[str, Any]) -> None:
    hillside_data[key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(hillside_data)

    assert f"{HILLSIDE_PATH}.{message}" == str(error_info.value)


@pytest.mark.parametrize("key", ["grade", "uphill_direction"])
def test_read_rejects_missing_values(key: str, hillside_data: dict[str, Any]) -> None:
    del hillside_data[key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(hillside_data)

    assert f"{HILLSIDE_PATH}.{key}: missing" == str(error_info.value)


def test_read_accepts_a_level_hillside(hillside_data: dict[str, Any]) -> None:
    hillside_data["grade"] = 0

    assert 0.0 == read(hillside_data).grade


def test_write(hillside_data: dict[str, Any], hillside: Hillside) -> None:
    assert hillside_data == HillsideWriter().write(hillside)


def test_write_then_read_round_trips(hillside: Hillside) -> None:
    assert hillside == read(HillsideWriter().write(hillside))
