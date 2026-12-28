import json
from pathlib import Path
from typing import Any

import pytest

from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.layout_file import LayoutReader, LayoutWriter
from quarrygen.services.layout.quarry_layout import Rocks
from quarrygen.services.layout.rocks_section import RocksReader, RocksWriter
from tests.constants.build import BUILD_LAYOUT_FILE
from tests.constants.layout import FIXTURES_FOLDER
from tests.constants.rocks import (
    ROCK_BAD_FOOT_RUBBLE,
    ROCK_BAD_NESTED,
    ROCK_BAD_VALUES,
    ROCK_DATA,
    ROCK_FOOT_LIMITS,
    ROCK_FOOT_RUBBLE,
)
from tests.rock_support import foot_rubble, rock_data, rocks

ROCKS_PATH = "layout.rocks"


def read(values: dict[str, Any]) -> Rocks:
    return RocksReader().read(LayoutFields(values, ROCKS_PATH))


def layout_data() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[4] / FIXTURES_FOLDER / BUILD_LAYOUT_FILE
    return json.loads(path.read_text(encoding="utf-8"))


def test_read() -> None:
    assert rocks() == read(rock_data())


def test_write_gives_what_read_takes() -> None:
    assert rock_data() == RocksWriter().write(rocks())


@pytest.mark.parametrize(("key", "value"), ROCK_BAD_VALUES)
def test_read_rejects_a_value(key: str, value: Any) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        read(rock_data(**{key: value}))

    assert error_info.value.field_path.startswith(f"{ROCKS_PATH}.{key}")


@pytest.mark.parametrize(("section", "key", "value"), ROCK_BAD_NESTED)
def test_read_rejects_a_pile_value(section: str, key: str, value: Any) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        read(rock_data(**{section: {**ROCK_DATA[section], key: value}}))

    assert error_info.value.field_path.startswith(f"{ROCKS_PATH}.{section}.{key}")


def test_read_and_write_take_the_foot_rubble() -> None:
    values = rock_data(foot_rubble=ROCK_FOOT_RUBBLE)

    found = read(values)

    assert rocks(foot_rubble=foot_rubble()) == found
    assert values == RocksWriter().write(found)


def test_rocks_without_foot_rubble_read_and_write_none() -> None:
    assert read(rock_data()).foot_rubble is None
    assert "foot_rubble" not in RocksWriter().write(rocks())


@pytest.mark.parametrize(("key", "lowest", "highest"), ROCK_FOOT_LIMITS)
def test_read_takes_foot_rubble_up_to_its_limits(key: str, lowest: float, highest: float) -> None:
    found = [read(rock_data(foot_rubble={**ROCK_FOOT_RUBBLE, key: value})).foot_rubble for value in (lowest, highest)]

    assert [foot_rubble(**{key: lowest}), foot_rubble(**{key: highest})] == found


@pytest.mark.parametrize(("key", "value"), ROCK_BAD_FOOT_RUBBLE)
def test_read_rejects_a_foot_rubble_value(key: str, value: Any) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        read(rock_data(foot_rubble={**ROCK_FOOT_RUBBLE, key: value}))

    assert f"{ROCKS_PATH}.foot_rubble.{key}" == error_info.value.field_path


@pytest.mark.parametrize("key", list(ROCK_FOOT_RUBBLE))
def test_read_rejects_foot_rubble_with_a_missing_field(key: str) -> None:
    with pytest.raises(LayoutFormatError, match=rf"^layout\.rocks\.foot_rubble\.{key}: missing$"):
        read(rock_data(foot_rubble={name: value for name, value in ROCK_FOOT_RUBBLE.items() if name != key}))


@pytest.mark.parametrize("value", [None, [], 3.0, "rubble"])
def test_read_rejects_foot_rubble_that_is_no_section(value: Any) -> None:
    with pytest.raises(LayoutFormatError, match=r"^layout\.rocks\.foot_rubble: "):
        read(rock_data(foot_rubble=value))


def test_read_rejects_two_pieces_of_one_name() -> None:
    piece = ROCK_DATA["pieces"][0]

    with pytest.raises(LayoutFormatError, match="unique"):
        read(rock_data(pieces=[piece, piece]))


@pytest.mark.parametrize("key", list(ROCK_DATA))
def test_read_rejects_a_missing_field(key: str) -> None:
    values = rock_data()
    del values[key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(values)

    assert f"{ROCKS_PATH}.{key}" == error_info.value.field_path


def test_the_layout_reads_and_writes_the_rocks_section() -> None:
    layout = LayoutReader().read({**layout_data(), "rocks": rock_data()})

    assert rocks() == layout.rocks
    assert rock_data() == LayoutWriter().write(layout)["rocks"]


def test_a_layout_without_rocks_writes_none() -> None:
    data = layout_data()
    data.pop("rocks", None)

    layout = LayoutReader().read(data)

    assert layout.rocks is None
    assert "rocks" not in LayoutWriter().write(layout)


def test_read_rejects_piece_weights_without_a_finite_sum() -> None:
    values = rock_data(pieces=[{**piece, "weight": 1e308} for piece in ROCK_DATA["pieces"]])

    with pytest.raises(LayoutFormatError) as error_info:
        read(values)

    assert error_info.value.field_path.endswith(".pieces")
