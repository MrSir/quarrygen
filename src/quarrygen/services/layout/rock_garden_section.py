from typing import Any

from quarrygen.constants import (
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_BOULDERS_KEY,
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
from quarrygen.services.layout.boulders_section import BouldersReader, BouldersWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import BoulderFill, RockGarden


class RockGardenReader:
    def read(self, fields: LayoutFields) -> RockGarden:
        length = fields.number_between(LAYOUT_LENGTH_KEY, ROCK_GARDEN_MIN_SIZE, ROCK_GARDEN_MAX_SIZE)
        width = fields.number_between(LAYOUT_WIDTH_KEY, ROCK_GARDEN_MIN_SIZE, ROCK_GARDEN_MAX_SIZE)
        depth = fields.number_between(LAYOUT_DEPTH_KEY, ROCK_GARDEN_MIN_DEPTH, ROCK_GARDEN_MAX_DEPTH)
        return RockGarden(
            fields.pair(LAYOUT_CENTRE_KEY),
            length,
            width,
            fields.number_between(
                LAYOUT_ANGLE_DEGREES_KEY, -ROCK_GARDEN_MAX_ANGLE_DEGREES, ROCK_GARDEN_MAX_ANGLE_DEGREES
            ),
            depth,
            self._side_width(fields, min(length, width) / 2.0),
            fields.text(LAYOUT_SURFACE_KEY),
            self._boulders(fields, depth),
        )

    @staticmethod
    def _boulders(fields: LayoutFields, depth: float) -> BoulderFill | None:
        if not fields.has(LAYOUT_BOULDERS_KEY):
            return None
        return BouldersReader().read(fields.section(LAYOUT_BOULDERS_KEY), depth)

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
        values: dict[str, Any] = {
            LAYOUT_CENTRE_KEY: list(garden.centre),
            LAYOUT_LENGTH_KEY: garden.length,
            LAYOUT_WIDTH_KEY: garden.width,
            LAYOUT_ANGLE_DEGREES_KEY: garden.angle_degrees,
            LAYOUT_DEPTH_KEY: garden.depth,
            LAYOUT_SIDE_WIDTH_KEY: garden.side_width,
            LAYOUT_SURFACE_KEY: garden.surface,
        }
        if garden.boulders is not None:
            values[LAYOUT_BOULDERS_KEY] = BouldersWriter().write(garden.boulders)
        return values
