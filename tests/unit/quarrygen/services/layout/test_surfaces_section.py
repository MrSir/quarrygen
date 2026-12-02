from typing import Any

import pytest

from quarrygen.constants import SURFACE_INDEX_LIMIT
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Surfaces
from quarrygen.services.layout.surfaces_section import SurfacesReader, SurfacesWriter

SURFACES_PATH = "layout.surfaces"


def read(data: dict[str, Any]) -> Surfaces:
    return SurfacesReader().read(LayoutFields(data, SURFACES_PATH))


def test_read(surfaces_data: dict[str, Any], surfaces: Surfaces) -> None:
    assert surfaces == read(surfaces_data)


def test_read_accepts_the_most_names_the_grid_can_index(surfaces_data: dict[str, Any]) -> None:
    surfaces_data["names"] = [f"S{index}" for index in range(SURFACE_INDEX_LIMIT)]
    surfaces_data["zones"] = dict.fromkeys(surfaces_data["zones"], "S0")

    assert SURFACE_INDEX_LIMIT == len(read(surfaces_data).names)


def test_read_rejects_more_names_than_the_grid_can_index(surfaces_data: dict[str, Any]) -> None:
    surfaces_data["names"] = [f"S{index}" for index in range(SURFACE_INDEX_LIMIT + 1)]

    with pytest.raises(LayoutFormatError) as error_info:
        read(surfaces_data)

    assert f"{SURFACES_PATH}.names: must hold at most {SURFACE_INDEX_LIMIT}, holds {SURFACE_INDEX_LIMIT + 1}" == str(
        error_info.value
    )


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ([], "names: must not be empty"),
        ("Grass", "names: must be a list"),
        (["Grass", ""], "names[1]: must be a non-empty string"),
        (["Grass", 3], "names[1]: must be a non-empty string"),
        (["Grass", "Rock", "Grass"], "names: names must be unique, are ['Grass', 'Rock', 'Grass']"),
    ],
)
def test_read_rejects_bad_names(value: Any, message: str, surfaces_data: dict[str, Any]) -> None:
    surfaces_data["names"] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(surfaces_data)

    assert f"{SURFACES_PATH}.{message}" == str(error_info.value)


@pytest.mark.parametrize("zone", ["outside", "face", "shelf", "floor"])
def test_read_rejects_a_zone_surface_not_in_the_names(zone: str, surfaces_data: dict[str, Any]) -> None:
    surfaces_data["zones"][zone] = "Lava"

    with pytest.raises(LayoutFormatError) as error_info:
        read(surfaces_data)

    assert f"{SURFACES_PATH}.zones.{zone}: must be one of {list(surfaces_data['names'])}, is 'Lava'" == str(
        error_info.value
    )


@pytest.mark.parametrize("zone", ["outside", "face", "shelf", "floor"])
def test_read_rejects_a_missing_zone(zone: str, surfaces_data: dict[str, Any]) -> None:
    del surfaces_data["zones"][zone]

    with pytest.raises(LayoutFormatError) as error_info:
        read(surfaces_data)

    assert f"{SURFACES_PATH}.zones.{zone}: missing" == str(error_info.value)


@pytest.mark.parametrize("key", ["names", "zones"])
def test_read_rejects_a_missing_value(key: str, surfaces_data: dict[str, Any]) -> None:
    del surfaces_data[key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(surfaces_data)

    assert f"{SURFACES_PATH}.{key}: missing" == str(error_info.value)


def test_write(surfaces_data: dict[str, Any], surfaces: Surfaces) -> None:
    assert surfaces_data == SurfacesWriter().write(surfaces)


def test_write_then_read_round_trips(surfaces: Surfaces) -> None:
    assert surfaces == read(SurfacesWriter().write(surfaces))
