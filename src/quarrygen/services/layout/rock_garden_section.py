from typing import Any

from quarrygen.constants import (
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_CENTRE_KEY,
    LAYOUT_DEPTH_KEY,
    LAYOUT_LENGTH_KEY,
    LAYOUT_SIDE_WIDTH_KEY,
    LAYOUT_SURFACE_KEY,
    LAYOUT_WIDTH_KEY,
    ROCK_GARDEN_MAX_ANGLE_DEGREES,
    ROCK_GARDEN_MAX_DEPTH,
    ROCK_GARDEN_MAX_SIZE,
    ROCK_GARDEN_MIN_DEPTH,
    ROCK_GARDEN_MIN_SIDE_WIDTH,
    ROCK_GARDEN_MIN_SIZE,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import RockGarden


class RockGardenReader:
    def read(self, fields: LayoutFields) -> RockGarden:
        length = fields.number_between(LAYOUT_LENGTH_KEY, ROCK_GARDEN_MIN_SIZE, ROCK_GARDEN_MAX_SIZE)
        width = fields.number_between(LAYOUT_WIDTH_KEY, ROCK_GARDEN_MIN_SIZE, ROCK_GARDEN_MAX_SIZE)
        return RockGarden(
            fields.pair(LAYOUT_CENTRE_KEY),
            length,
            width,
            fields.number_between(
                LAYOUT_ANGLE_DEGREES_KEY, -ROCK_GARDEN_MAX_ANGLE_DEGREES, ROCK_GARDEN_MAX_ANGLE_DEGREES
            ),
            fields.number_between(LAYOUT_DEPTH_KEY, ROCK_GARDEN_MIN_DEPTH, ROCK_GARDEN_MAX_DEPTH),
            self._side_width(fields, min(length, width) / 2.0),
            fields.text(LAYOUT_SURFACE_KEY),
        )

    @staticmethod
    def _side_width(fields: LayoutFields, limit: float) -> float:
        value = fields.number(LAYOUT_SIDE_WIDTH_KEY)
        if not ROCK_GARDEN_MIN_SIDE_WIDTH <= value < limit:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_SIDE_WIDTH_KEY),
                f"must be at least {ROCK_GARDEN_MIN_SIDE_WIDTH} and less than {limit}, is {value}",
            )
        return value


class RockGardenWriter:
    def write(self, garden: RockGarden) -> dict[str, Any]:
        return {
            LAYOUT_CENTRE_KEY: list(garden.centre),
            LAYOUT_LENGTH_KEY: garden.length,
            LAYOUT_WIDTH_KEY: garden.width,
            LAYOUT_ANGLE_DEGREES_KEY: garden.angle_degrees,
            LAYOUT_DEPTH_KEY: garden.depth,
            LAYOUT_SIDE_WIDTH_KEY: garden.side_width,
            LAYOUT_SURFACE_KEY: garden.surface,
        }
