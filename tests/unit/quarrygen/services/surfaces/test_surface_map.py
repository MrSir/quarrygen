import dataclasses

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, Surfaces
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.surfaces.surface_map import SurfaceGrid, SurfaceMapBuilder, SurfaceZoneMap, surface_map
from tests.constants.build import SURFACE_NAMES
from tests.constants.surfaces import ZONE_COORDINATES, ZONE_NAMES

SURFACE_MAP = "quarrygen.services.surfaces.surface_map"
SHAPE = (2, 3)


def area(name: str, surface: str, cells: tuple[tuple[int, int], ...]) -> SurfaceArea:
    mask = np.zeros(SHAPE, dtype=np.bool_)
    for cell in cells:
        mask[cell] = True
    return SurfaceArea(name, surface, mask)


def test_surface_grid_name_grid_looks_up_each_index() -> None:
    grid = SurfaceGrid(("Grass", "Rock", "Gravel"), np.array([[0, 2], [1, 0]], dtype=np.uint8))

    assert [["Grass", "Gravel"], ["Rock", "Grass"]] == grid.name_grid().tolist()


def test_zone_map_areas_are_outside_face_shelf_and_floor_in_that_order(surfaces: Surfaces) -> None:
    result = SurfaceZoneMap(surfaces.zones).areas(np.asarray(ZONE_COORDINATES))

    assert [("outside", "Grass"), ("face", "Rock"), ("shelf", "Gravel"), ("floor", "HardDirt")] == [
        (found.name, found.surface) for found in result
    ]


def test_zone_map_areas_split_the_terrace_coordinate_at_the_face_tops_and_toes(surfaces: Surfaces) -> None:
    coordinates = np.asarray(ZONE_COORDINATES)

    result = SurfaceZoneMap(surfaces.zones).areas(coordinates)

    found = np.select([found.mask for found in result], [found.name for found in result], default="")
    assert list(ZONE_NAMES) == found.tolist()


def test_zone_map_areas_give_each_coordinate_exactly_one_zone(surfaces: Surfaces) -> None:
    coordinates = np.linspace(-5.0, 10.0, 1501).reshape(1501, 1)

    result = SurfaceZoneMap(surfaces.zones).areas(coordinates)

    np.testing.assert_array_equal(np.ones((1501, 1)), np.sum([found.mask for found in result], axis=0))


def test_builder_build_applies_the_rules_in_order_with_later_rules_winning(surfaces: Surfaces) -> None:
    rules = (
        area("ground", "Grass", tuple((row, column) for row in range(2) for column in range(3))),
        area("road", "Dirt", ((0, 1), (1, 1))),
        area("ramp", "Stones", ((1, 1),)),
    )

    result = SurfaceMapBuilder(surfaces).build(rules)

    assert [["Grass", "Dirt", "Grass"], ["Grass", "Stones", "Grass"]] == result.name_grid().tolist()
    assert (SURFACE_NAMES, np.dtype(np.uint8)) == (result.names, result.indices.dtype)


def test_builder_build_leaves_uncovered_cells_on_the_first_name(surfaces: Surfaces) -> None:
    result = SurfaceMapBuilder(surfaces).build((area("road", "Rock", ((0, 0),)),))

    assert [["Rock", SURFACE_NAMES[0], SURFACE_NAMES[0]], [SURFACE_NAMES[0]] * 3] == result.name_grid().tolist()


@pytest.mark.parametrize("name", SURFACE_NAMES)
def test_builder_index_is_the_position_in_the_surface_names(name: str, surfaces: Surfaces) -> None:
    assert SURFACE_NAMES.index(name) == SurfaceMapBuilder(surfaces).index(area("rule", name, ()))


def test_builder_index_rejects_a_surface_not_in_the_names(surfaces: Surfaces) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        SurfaceMapBuilder(surfaces).index(area("lobe_hollow_water", "Water", ()))

    assert "layout.surfaces.names: has no surface 'Water', which area 'lobe_hollow_water' uses" == str(error_info.value)


def test_builder_build_rejects_a_rule_with_an_unknown_surface(surfaces: Surfaces) -> None:
    with pytest.raises(LayoutFormatError):
        SurfaceMapBuilder(surfaces).build((area("ground", "Grass", ()), area("pond", "Water", ((0, 0),))))


def test_surface_map_puts_the_zones_before_the_given_areas(
    quarry_layout: QuarryLayout, surfaces: Surfaces, mocker: pytest_mock.MockerFixture
) -> None:
    zone_map = mocker.patch(f"{SURFACE_MAP}.SurfaceZoneMap")
    builder = mocker.patch(f"{SURFACE_MAP}.SurfaceMapBuilder")
    zones = (area("outside", "Grass", ()),)
    zone_map.return_value.areas.return_value = zones
    coordinates = np.zeros(SHAPE)
    areas = (area("road", "Dirt", ()),)

    result = surface_map(dataclasses.replace(quarry_layout, surfaces=surfaces), coordinates, areas)

    zone_map.assert_called_once_with(surfaces.zones)
    zone_map.return_value.areas.assert_called_once_with(coordinates)
    builder.assert_called_once_with(surfaces)
    builder.return_value.build.assert_called_once_with(zones + areas)
    assert builder.return_value.build.return_value == result


def test_surface_map_needs_a_surfaces_section(quarry_layout: QuarryLayout) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        surface_map(quarry_layout, np.zeros(SHAPE), ())

    assert "layout.surfaces: missing" == str(error_info.value)
