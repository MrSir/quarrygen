from typing import Any

from quarrygen.constants import (
    LAYOUT_FACE_ZONE_KEY,
    LAYOUT_FLOOR_ZONE_KEY,
    LAYOUT_NAMES_KEY,
    LAYOUT_OUTSIDE_ZONE_KEY,
    LAYOUT_SHELF_ZONE_KEY,
    LAYOUT_ZONES_KEY,
    SURFACE_INDEX_LIMIT,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Surfaces, SurfaceZones


class SurfacesReader:
    def read(self, fields: LayoutFields) -> Surfaces:
        names = self._names(fields)
        zones = fields.section(LAYOUT_ZONES_KEY)
        return Surfaces(
            names,
            SurfaceZones(
                zones.choice(LAYOUT_OUTSIDE_ZONE_KEY, names),
                zones.choice(LAYOUT_FACE_ZONE_KEY, names),
                zones.choice(LAYOUT_SHELF_ZONE_KEY, names),
                zones.choice(LAYOUT_FLOOR_ZONE_KEY, names),
            ),
        )

    @staticmethod
    def _names(fields: LayoutFields) -> tuple[str, ...]:
        names = fields.texts(LAYOUT_NAMES_KEY)
        fields.check_unique(LAYOUT_NAMES_KEY, names)
        if len(names) > SURFACE_INDEX_LIMIT:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_NAMES_KEY), f"must hold at most {SURFACE_INDEX_LIMIT}, holds {len(names)}"
            )
        return names


class SurfacesWriter:
    def write(self, surfaces: Surfaces) -> dict[str, Any]:
        zones = surfaces.zones
        return {
            LAYOUT_NAMES_KEY: list(surfaces.names),
            LAYOUT_ZONES_KEY: {
                LAYOUT_OUTSIDE_ZONE_KEY: zones.outside,
                LAYOUT_FACE_ZONE_KEY: zones.face,
                LAYOUT_SHELF_ZONE_KEY: zones.shelf,
                LAYOUT_FLOOR_ZONE_KEY: zones.floor,
            },
        }
