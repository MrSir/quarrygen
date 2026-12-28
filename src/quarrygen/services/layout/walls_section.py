from typing import Any

from quarrygen.constants import (
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_BACK_DEPTH_KEY,
    LAYOUT_BED_HEIGHT_KEY,
    LAYOUT_BLASTED_KEY,
    LAYOUT_BLOCK_WIDTH_KEY,
    LAYOUT_CLEARANCE_KEY,
    LAYOUT_CREST_BLOCK_KEY,
    LAYOUT_CREST_BREAK_KEY,
    LAYOUT_CREST_DROP_KEY,
    LAYOUT_CREST_NOISE_KEY,
    LAYOUT_DEPTH_KEY,
    LAYOUT_END_TAPER_KEY,
    LAYOUT_END_TUCK_KEY,
    LAYOUT_FACE_KEY,
    LAYOUT_FACE_NAMES,
    LAYOUT_FACET_SIZE_KEY,
    LAYOUT_FOOT_DEPTH_KEY,
    LAYOUT_LENGTH_KEY,
    LAYOUT_LUMP_SIZE_KEY,
    LAYOUT_SAWN_KEY,
    LAYOUT_SECTION_LENGTH_KEY,
    LAYOUT_SEED_KEY,
    LAYOUT_SPACING_KEY,
    LAYOUT_STAND_OFF_KEY,
    LAYOUT_STEP_HEIGHT_KEY,
    LAYOUT_STYLE_BLEND_KEY,
    LAYOUT_STYLE_KEY,
    LAYOUT_TRIANGLES_KEY,
    LAYOUT_WALL_ZONES_KEY,
    LAYOUT_WEATHERED_KEY,
    WALL_ACCENT_STYLES,
    WALL_EDGE_STEPS,
    WALL_MAX_FEATURE_SIZE,
    WALL_MAX_OFFSET,
    WALL_MAX_RELIEF_DEPTH,
    WALL_MAX_SECTION_LENGTH,
    WALL_MAX_SPACING,
    WALL_MAX_TRIANGLES,
    WALL_MAX_ZONE_LENGTH,
    WALL_MIN_FEATURE_SIZE,
    WALL_MIN_SECTION_LENGTH,
    WALL_MIN_SPACING,
    WALL_MIN_THICKNESS,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import BlastedWall, QuarryWalls, SawnWall, WallZone, WeatheredWall


class WallsReader:
    def read(self, fields: LayoutFields) -> QuarryWalls:
        return QuarryWalls(
            fields.integer(LAYOUT_SEED_KEY),
            fields.number_between(LAYOUT_SECTION_LENGTH_KEY, WALL_MIN_SECTION_LENGTH, WALL_MAX_SECTION_LENGTH),
            fields.number_between(LAYOUT_SPACING_KEY, WALL_MIN_SPACING, WALL_MAX_SPACING),
            fields.number_between(LAYOUT_STAND_OFF_KEY, 0.0, WALL_MAX_OFFSET),
            fields.number_between(LAYOUT_BACK_DEPTH_KEY, WALL_MIN_SPACING, WALL_MAX_OFFSET),
            fields.number_between(LAYOUT_FOOT_DEPTH_KEY, 0.0, WALL_MAX_OFFSET),
            fields.number_between(LAYOUT_CREST_NOISE_KEY, 0.0, 1.0),
            fields.number_between(LAYOUT_CREST_DROP_KEY, 0.0, 1.0),
            fields.number_between(LAYOUT_CREST_BREAK_KEY, 0.0, 1.0),
            fields.number_between(LAYOUT_CREST_BLOCK_KEY, WALL_MIN_FEATURE_SIZE, WALL_MAX_FEATURE_SIZE),
            fields.number_between(LAYOUT_CLEARANCE_KEY, 0.0, WALL_MAX_OFFSET),
            fields.number_between(LAYOUT_END_TAPER_KEY, 0.0, WALL_MAX_SECTION_LENGTH),
            self._end_tuck(fields),
            self._triangles(fields),
            self._depth(fields),
            BlastedWall(
                *self._sizes(
                    fields.section(LAYOUT_BLASTED_KEY),
                    LAYOUT_BED_HEIGHT_KEY,
                    LAYOUT_BLOCK_WIDTH_KEY,
                    LAYOUT_FACET_SIZE_KEY,
                )
            ),
            SawnWall(*self._sizes(fields.section(LAYOUT_SAWN_KEY), LAYOUT_STEP_HEIGHT_KEY, LAYOUT_BLOCK_WIDTH_KEY)),
            WeatheredWall(*self._sizes(fields.section(LAYOUT_WEATHERED_KEY), LAYOUT_LUMP_SIZE_KEY)),
            fields.number_between(LAYOUT_STYLE_BLEND_KEY, WALL_MIN_SPACING, WALL_MAX_SECTION_LENGTH),
            tuple(self._zone(zone) for zone in fields.sections(LAYOUT_WALL_ZONES_KEY)),
        )

    @staticmethod
    def _triangles(fields: LayoutFields) -> tuple[int, ...]:
        counts = tuple(int(value) for value in fields.positive_numbers(LAYOUT_TRIANGLES_KEY, len(WALL_EDGE_STEPS)))
        if counts[0] > WALL_MAX_TRIANGLES:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_TRIANGLES_KEY), f"must be at most {WALL_MAX_TRIANGLES}, are {list(counts)}"
            )
        if any(after >= before for before, after in zip(counts, counts[1:], strict=False)):
            raise LayoutFormatError(fields.child_path(LAYOUT_TRIANGLES_KEY), f"must fall, are {list(counts)}")
        return counts

    @staticmethod
    def _end_tuck(fields: LayoutFields) -> float:
        tuck = fields.number_between(LAYOUT_END_TUCK_KEY, 0.0, WALL_MAX_OFFSET)
        back = fields.number(LAYOUT_BACK_DEPTH_KEY)
        if tuck >= back:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_END_TUCK_KEY), f"must be below {LAYOUT_BACK_DEPTH_KEY} {back}, is {tuck}"
            )
        if back - tuck < WALL_MIN_THICKNESS:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_END_TUCK_KEY),
                f"must leave {WALL_MIN_THICKNESS} m of rock in front of {LAYOUT_BACK_DEPTH_KEY} {back}, is {tuck}",
            )
        return tuck

    @staticmethod
    def _depth(fields: LayoutFields) -> float:
        depth = fields.positive_number(LAYOUT_DEPTH_KEY)
        if depth > WALL_MAX_RELIEF_DEPTH:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_DEPTH_KEY), f"must be at most {WALL_MAX_RELIEF_DEPTH}, is {depth}"
            )
        return depth

    @staticmethod
    def _sizes(fields: LayoutFields, *keys: str) -> tuple[float, ...]:
        return tuple(fields.number_between(key, WALL_MIN_FEATURE_SIZE, WALL_MAX_FEATURE_SIZE) for key in keys)

    @staticmethod
    def _zone(zone: LayoutFields) -> WallZone:
        return WallZone(
            zone.choice(LAYOUT_STYLE_KEY, WALL_ACCENT_STYLES),
            LAYOUT_FACE_NAMES[zone.choice(LAYOUT_FACE_KEY, tuple(LAYOUT_FACE_NAMES))],
            zone.number(LAYOUT_ANGLE_DEGREES_KEY),
            zone.number_between(LAYOUT_LENGTH_KEY, 0.0, WALL_MAX_ZONE_LENGTH),
        )


class WallsWriter:
    def write(self, walls: QuarryWalls) -> dict[str, Any]:
        faces = {index: name for name, index in LAYOUT_FACE_NAMES.items()}
        return {
            LAYOUT_SEED_KEY: walls.seed,
            LAYOUT_SECTION_LENGTH_KEY: walls.section_length,
            LAYOUT_SPACING_KEY: walls.spacing,
            LAYOUT_STAND_OFF_KEY: walls.stand_off,
            LAYOUT_BACK_DEPTH_KEY: walls.back_depth,
            LAYOUT_FOOT_DEPTH_KEY: walls.foot_depth,
            LAYOUT_CREST_NOISE_KEY: walls.crest_noise,
            LAYOUT_CREST_DROP_KEY: walls.crest_drop,
            LAYOUT_CREST_BREAK_KEY: walls.crest_break,
            LAYOUT_CREST_BLOCK_KEY: walls.crest_block,
            LAYOUT_CLEARANCE_KEY: walls.clearance,
            LAYOUT_END_TAPER_KEY: walls.end_taper,
            LAYOUT_END_TUCK_KEY: walls.end_tuck,
            LAYOUT_TRIANGLES_KEY: list(walls.triangles),
            LAYOUT_DEPTH_KEY: walls.depth,
            LAYOUT_BLASTED_KEY: {
                LAYOUT_BED_HEIGHT_KEY: walls.blasted.bed_height,
                LAYOUT_BLOCK_WIDTH_KEY: walls.blasted.block_width,
                LAYOUT_FACET_SIZE_KEY: walls.blasted.facet_size,
            },
            LAYOUT_SAWN_KEY: {
                LAYOUT_STEP_HEIGHT_KEY: walls.sawn.step_height,
                LAYOUT_BLOCK_WIDTH_KEY: walls.sawn.block_width,
            },
            LAYOUT_WEATHERED_KEY: {LAYOUT_LUMP_SIZE_KEY: walls.weathered.lump_size},
            LAYOUT_STYLE_BLEND_KEY: walls.style_blend,
            LAYOUT_WALL_ZONES_KEY: [
                {
                    LAYOUT_STYLE_KEY: zone.style,
                    LAYOUT_FACE_KEY: faces[zone.face],
                    LAYOUT_ANGLE_DEGREES_KEY: zone.angle_degrees,
                    LAYOUT_LENGTH_KEY: zone.length,
                }
                for zone in walls.zones
            ],
        }
