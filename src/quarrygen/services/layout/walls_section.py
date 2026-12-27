from typing import Any

from quarrygen.constants import (
    LAYOUT_BACK_DEPTH_KEY,
    LAYOUT_BED_HEIGHT_KEY,
    LAYOUT_BLASTED_KEY,
    LAYOUT_BLOCK_WIDTH_KEY,
    LAYOUT_COLLISION_TOLERANCE_KEY,
    LAYOUT_CREST_DROP_KEY,
    LAYOUT_CREST_NOISE_KEY,
    LAYOUT_DEPTH_KEY,
    LAYOUT_FACE_KEY,
    LAYOUT_FACE_NAMES,
    LAYOUT_FACET_SIZE_KEY,
    LAYOUT_FOOT_DEPTH_KEY,
    LAYOUT_INDEX_KEY,
    LAYOUT_MAPS_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_PATCH_SIZE_KEY,
    LAYOUT_RELIEF_KEY,
    LAYOUT_SCANNED_KEY,
    LAYOUT_SECTION_LENGTH_KEY,
    LAYOUT_SECTIONS_KEY,
    LAYOUT_SEED_KEY,
    LAYOUT_SPACING_KEY,
    LAYOUT_STAND_OFF_KEY,
    LAYOUT_TRIANGLES_KEY,
    WALL_EDGE_STEPS,
    WALL_MAX_COLLISION_TOLERANCE,
    WALL_MAX_FEATURE_SIZE,
    WALL_MAX_OFFSET,
    WALL_MAX_RELIEF_DEPTH,
    WALL_MAX_SECTION_LENGTH,
    WALL_MAX_SPACING,
    WALL_MAX_TRIANGLES,
    WALL_MIN_FEATURE_SIZE,
    WALL_MIN_SECTION_LENGTH,
    WALL_MIN_SPACING,
    WALL_RELIEFS,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import BlastedWall, QuarryWalls, ScannedWall, WallSectionSpot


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
            self._triangles(fields),
            fields.number_between(LAYOUT_COLLISION_TOLERANCE_KEY, 0.0, WALL_MAX_COLLISION_TOLERANCE),
            self._blasted(fields.section(LAYOUT_BLASTED_KEY)),
            self._scanned(fields.section(LAYOUT_SCANNED_KEY)),
            self._sections(fields),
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
    def _blasted(fields: LayoutFields) -> BlastedWall:
        depth = fields.positive_number(LAYOUT_DEPTH_KEY)
        if depth > WALL_MAX_RELIEF_DEPTH:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_DEPTH_KEY), f"must be at most {WALL_MAX_RELIEF_DEPTH}, is {depth}"
            )
        return BlastedWall(
            depth,
            *(
                fields.number_between(key, WALL_MIN_FEATURE_SIZE, WALL_MAX_FEATURE_SIZE)
                for key in (LAYOUT_BED_HEIGHT_KEY, LAYOUT_BLOCK_WIDTH_KEY, LAYOUT_FACET_SIZE_KEY)
            ),
        )

    @staticmethod
    def _scanned(fields: LayoutFields) -> ScannedWall:
        maps = fields.texts(LAYOUT_MAPS_KEY)
        fields.check_unique(LAYOUT_MAPS_KEY, maps)
        return ScannedWall(
            maps, fields.number_between(LAYOUT_PATCH_SIZE_KEY, WALL_MIN_FEATURE_SIZE, WALL_MAX_FEATURE_SIZE)
        )

    @staticmethod
    def _sections(fields: LayoutFields) -> tuple[WallSectionSpot, ...]:
        spots = tuple(
            WallSectionSpot(
                spot.text(LAYOUT_NAME_KEY),
                LAYOUT_FACE_NAMES[spot.choice(LAYOUT_FACE_KEY, tuple(LAYOUT_FACE_NAMES))],
                spot.integer(LAYOUT_INDEX_KEY),
                spot.choice(LAYOUT_RELIEF_KEY, WALL_RELIEFS),
            )
            for spot in fields.sections(LAYOUT_SECTIONS_KEY)
        )
        fields.check_unique(LAYOUT_SECTIONS_KEY, tuple(spot.name for spot in spots))
        return spots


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
            LAYOUT_TRIANGLES_KEY: list(walls.triangles),
            LAYOUT_COLLISION_TOLERANCE_KEY: walls.collision_tolerance,
            LAYOUT_BLASTED_KEY: {
                LAYOUT_DEPTH_KEY: walls.blasted.depth,
                LAYOUT_BED_HEIGHT_KEY: walls.blasted.bed_height,
                LAYOUT_BLOCK_WIDTH_KEY: walls.blasted.block_width,
                LAYOUT_FACET_SIZE_KEY: walls.blasted.facet_size,
            },
            LAYOUT_SCANNED_KEY: {
                LAYOUT_MAPS_KEY: list(walls.scanned.maps),
                LAYOUT_PATCH_SIZE_KEY: walls.scanned.patch_size,
            },
            LAYOUT_SECTIONS_KEY: [
                {
                    LAYOUT_NAME_KEY: spot.name,
                    LAYOUT_FACE_KEY: faces[spot.face],
                    LAYOUT_INDEX_KEY: spot.index,
                    LAYOUT_RELIEF_KEY: spot.relief,
                }
                for spot in walls.sections
            ],
        }
