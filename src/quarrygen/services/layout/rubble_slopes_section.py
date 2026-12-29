from typing import Any

from quarrygen.constants import (
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_BANK_SLOPE_KEY,
    LAYOUT_BERM_HEIGHT_KEY,
    LAYOUT_BERM_WIDTH_KEY,
    LAYOUT_CREST_RADIUS_KEY,
    LAYOUT_EDGE_OFFSET_KEY,
    LAYOUT_FACE_KEY,
    LAYOUT_FACE_NAMES,
    LAYOUT_FOOT_RADIUS_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_RUBBLE_SLOPES_KEY,
    LAYOUT_SLOPE_KEY,
    LAYOUT_SURFACE_KEY,
    LAYOUT_WIDTH_KEY,
    MAX_RUBBLE_SLOPE,
)
from quarrygen.services.layout.layout_fields import LayoutFields
from quarrygen.services.layout.quarry_layout import RubbleSlope


class RubbleSlopesReader:
    def read(self, fields: LayoutFields) -> tuple[RubbleSlope, ...]:
        if not fields.has(LAYOUT_RUBBLE_SLOPES_KEY):
            return ()
        slopes = tuple(self._slope(slope) for slope in fields.sections(LAYOUT_RUBBLE_SLOPES_KEY))
        fields.check_unique(LAYOUT_RUBBLE_SLOPES_KEY, tuple(slope.name for slope in slopes))
        return slopes

    @staticmethod
    def _slope(fields: LayoutFields) -> RubbleSlope:
        return RubbleSlope(
            fields.text(LAYOUT_NAME_KEY),
            fields.number(LAYOUT_ANGLE_DEGREES_KEY),
            LAYOUT_FACE_NAMES[fields.choice(LAYOUT_FACE_KEY, tuple(LAYOUT_FACE_NAMES))],
            fields.number(LAYOUT_EDGE_OFFSET_KEY),
            fields.number_strictly_between(LAYOUT_SLOPE_KEY, 0.0, MAX_RUBBLE_SLOPE),
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.non_negative_number(LAYOUT_FOOT_RADIUS_KEY),
            fields.non_negative_number(LAYOUT_CREST_RADIUS_KEY),
            fields.positive_number(LAYOUT_BANK_SLOPE_KEY),
            fields.non_negative_number(LAYOUT_BERM_HEIGHT_KEY),
            fields.positive_number(LAYOUT_BERM_WIDTH_KEY),
            fields.text(LAYOUT_SURFACE_KEY),
        )


class RubbleSlopesWriter:
    def write(self, slopes: tuple[RubbleSlope, ...]) -> list[dict[str, Any]]:
        return [self._slope(slope) for slope in slopes]

    @staticmethod
    def _slope(slope: RubbleSlope) -> dict[str, Any]:
        return {
            LAYOUT_NAME_KEY: slope.name,
            LAYOUT_ANGLE_DEGREES_KEY: slope.angle_degrees,
            LAYOUT_FACE_KEY: next(name for name, index in LAYOUT_FACE_NAMES.items() if index == slope.face),
            LAYOUT_EDGE_OFFSET_KEY: slope.edge_offset,
            LAYOUT_SLOPE_KEY: slope.slope,
            LAYOUT_WIDTH_KEY: slope.width,
            LAYOUT_FOOT_RADIUS_KEY: slope.foot_radius,
            LAYOUT_CREST_RADIUS_KEY: slope.crest_radius,
            LAYOUT_BANK_SLOPE_KEY: slope.bank_slope,
            LAYOUT_BERM_HEIGHT_KEY: slope.berm_height,
            LAYOUT_BERM_WIDTH_KEY: slope.berm_width,
            LAYOUT_SURFACE_KEY: slope.surface,
        }
