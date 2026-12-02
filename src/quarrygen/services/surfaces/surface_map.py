from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from quarrygen.constants import (
    LAYOUT_FACE_ZONE_KEY,
    LAYOUT_FLOOR_ZONE_KEY,
    LAYOUT_NAMES_KEY,
    LAYOUT_OUTSIDE_ZONE_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_SHELF_ZONE_KEY,
    LAYOUT_SURFACES_KEY,
    LOWER_FACE_INDEX,
    TERRACE_FACE_COORDINATES,
    UPPER_FACE_INDEX,
)
from quarrygen.services.geometry.arrays import FloatArray, UInt8Array
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, Surfaces, SurfaceZones
from quarrygen.services.roads.road_footprint import SurfaceArea


@dataclass(frozen=True, eq=False)
class SurfaceGrid:
    names: tuple[str, ...]
    indices: UInt8Array

    def name_grid(self) -> npt.NDArray[np.str_]:
        return np.asarray(np.array(self.names)[self.indices])


class SurfaceZoneMap:
    def __init__(self, zones: SurfaceZones) -> None:
        self._zones = zones

    def areas(self, coordinates: FloatArray) -> tuple[SurfaceArea, ...]:
        upper_top, upper_toe = TERRACE_FACE_COORDINATES[UPPER_FACE_INDEX]
        lower_top, lower_toe = TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX]
        faces = ((coordinates >= upper_top) & (coordinates < upper_toe)) | (
            (coordinates >= lower_top) & (coordinates < lower_toe)
        )
        return (
            SurfaceArea(LAYOUT_OUTSIDE_ZONE_KEY, self._zones.outside, np.asarray(coordinates < upper_top)),
            SurfaceArea(LAYOUT_FACE_ZONE_KEY, self._zones.face, np.asarray(faces)),
            SurfaceArea(
                LAYOUT_SHELF_ZONE_KEY,
                self._zones.shelf,
                np.asarray((coordinates >= upper_toe) & (coordinates < lower_top)),
            ),
            SurfaceArea(LAYOUT_FLOOR_ZONE_KEY, self._zones.floor, np.asarray(coordinates >= lower_toe)),
        )


class SurfaceMapBuilder:
    def __init__(self, surfaces: Surfaces) -> None:
        self._surfaces = surfaces

    def build(self, rules: tuple[SurfaceArea, ...]) -> SurfaceGrid:
        indices = np.zeros(rules[0].mask.shape, dtype=np.uint8)
        for rule in rules:
            indices[rule.mask] = self.index(rule)
        return SurfaceGrid(self._surfaces.names, indices)

    def index(self, rule: SurfaceArea) -> int:
        if rule.surface not in self._surfaces.names:
            raise LayoutFormatError(
                f"{LAYOUT_ROOT_NAME}.{LAYOUT_SURFACES_KEY}.{LAYOUT_NAMES_KEY}",
                f"has no surface {rule.surface!r}, which area {rule.name!r} uses",
            )
        return self._surfaces.names.index(rule.surface)


def surface_map(layout: QuarryLayout, coordinates: FloatArray, areas: tuple[SurfaceArea, ...]) -> SurfaceGrid:
    surfaces = _surfaces(layout)
    return SurfaceMapBuilder(surfaces).build(SurfaceZoneMap(surfaces.zones).areas(coordinates) + areas)


def _surfaces(layout: QuarryLayout) -> Surfaces:
    if layout.surfaces is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_SURFACES_KEY}", "missing")
    return layout.surfaces
