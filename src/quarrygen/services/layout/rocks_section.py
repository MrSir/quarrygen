import sys
from typing import Any

from quarrygen.constants import (
    LAYOUT_AREA_CLEARANCE_KEY,
    LAYOUT_CLEARANCE_KEY,
    LAYOUT_COVERAGE_KEY,
    LAYOUT_DEPTH_KEY,
    LAYOUT_FLOOR_ROCKS_KEY,
    LAYOUT_FOOT_RUBBLE_KEY,
    LAYOUT_HEAP_PILES_KEY,
    LAYOUT_HEAPS_KEY,
    LAYOUT_LENGTH_KEY,
    LAYOUT_MAX_KEY,
    LAYOUT_MIN_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_PIECES_KEY,
    LAYOUT_PILES_KEY,
    LAYOUT_RADIUS_KEY,
    LAYOUT_ROCKS_PER_METRE_KEY,
    LAYOUT_ROCKS_PER_PILE_KEY,
    LAYOUT_SCALE_JITTER_KEY,
    LAYOUT_SEED_KEY,
    LAYOUT_SINK_KEY,
    LAYOUT_SIZE_KEY,
    LAYOUT_SPACING_KEY,
    LAYOUT_STANDOFF_KEY,
    LAYOUT_STRETCH_KEY,
    LAYOUT_TILT_KEY,
    LAYOUT_TOE_PILES_KEY,
    LAYOUT_WEIGHT_KEY,
    ROCK_FOOT_MAX_DENSITY,
    ROCK_FOOT_MIN_STRETCH,
    ROCK_MAX_SINK,
    ROCK_MAX_SIZE,
    ROCK_TILT_LIMIT_DEGREES,
    ROCK_TOE_MIN_SPACING,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import FootRubble, HeapPiles, RockPiece, RockRange, Rocks, ToePiles


class RocksReader:
    def read(self, fields: LayoutFields) -> Rocks:
        scale_jitter = fields.non_negative_number(LAYOUT_SCALE_JITTER_KEY)
        if scale_jitter >= 1.0:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_SCALE_JITTER_KEY), f"must be less than 1, is {scale_jitter}"
            )
        tilt = fields.non_negative_number(LAYOUT_TILT_KEY)
        if tilt > ROCK_TILT_LIMIT_DEGREES:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_TILT_KEY), f"must be at most {ROCK_TILT_LIMIT_DEGREES}, is {tilt}"
            )
        pieces = self._pieces(fields)
        names = tuple(piece.name for piece in pieces)
        return Rocks(
            fields.integer(LAYOUT_SEED_KEY),
            pieces,
            fields.non_negative_number(LAYOUT_CLEARANCE_KEY),
            fields.non_negative_number(LAYOUT_AREA_CLEARANCE_KEY),
            fields.number_between(LAYOUT_SINK_KEY, 0.0, ROCK_MAX_SINK),
            scale_jitter,
            tilt,
            self._toe_piles(fields.section(LAYOUT_TOE_PILES_KEY), names),
            self._heap_piles(fields.section(LAYOUT_HEAP_PILES_KEY)),
            fields.bounded_integer(LAYOUT_FLOOR_ROCKS_KEY, 0, sys.maxsize),
            self._foot_rubble(fields, names),
        )

    @staticmethod
    def _size(piece: LayoutFields) -> float:
        size = piece.positive_number(LAYOUT_SIZE_KEY)
        if size > ROCK_MAX_SIZE:
            raise LayoutFormatError(piece.child_path(LAYOUT_SIZE_KEY), f"must be at most {ROCK_MAX_SIZE}, is {size}")
        return size

    def _pieces(self, fields: LayoutFields) -> tuple[RockPiece, ...]:
        pieces = tuple(
            RockPiece(
                piece.text(LAYOUT_NAME_KEY),
                self._size(piece),
                piece.positive_number(LAYOUT_WEIGHT_KEY),
            )
            for piece in fields.sections(LAYOUT_PIECES_KEY)
        )
        if not pieces:
            raise LayoutFormatError(fields.child_path(LAYOUT_PIECES_KEY), "must not be empty")
        fields.check_unique(LAYOUT_PIECES_KEY, tuple(piece.name for piece in pieces))
        fields.check_total_weight(LAYOUT_PIECES_KEY, tuple(piece.weight for piece in pieces))
        return pieces

    @staticmethod
    def _known_pieces(fields: LayoutFields, known: tuple[str, ...]) -> tuple[str, ...]:
        pieces = fields.texts(LAYOUT_PIECES_KEY)
        unknown = [name for name in pieces if name not in known]
        if unknown:
            raise LayoutFormatError(fields.child_path(LAYOUT_PIECES_KEY), f"has no rock pieces {unknown}")
        return pieces

    def _foot_rubble(self, fields: LayoutFields, known: tuple[str, ...]) -> FootRubble | None:
        if not fields.has(LAYOUT_FOOT_RUBBLE_KEY):
            return None
        rubble = fields.section(LAYOUT_FOOT_RUBBLE_KEY)
        return FootRubble(
            self._known_pieces(rubble, known),
            rubble.number_between(LAYOUT_COVERAGE_KEY, 0.0, 1.0),
            rubble.number_between(LAYOUT_STRETCH_KEY, ROCK_FOOT_MIN_STRETCH, sys.float_info.max),
            rubble.number_between(LAYOUT_ROCKS_PER_METRE_KEY, 0.0, ROCK_FOOT_MAX_DENSITY),
            rubble.non_negative_number(LAYOUT_DEPTH_KEY),
        )

    def _toe_piles(self, fields: LayoutFields, known: tuple[str, ...]) -> ToePiles:
        return ToePiles(
            self._known_pieces(fields, known),
            fields.number_between(LAYOUT_SPACING_KEY, ROCK_TOE_MIN_SPACING, sys.float_info.max),
            self._range(fields.section(LAYOUT_ROCKS_PER_PILE_KEY)),
            fields.non_negative_number(LAYOUT_LENGTH_KEY),
            fields.non_negative_number(LAYOUT_STANDOFF_KEY),
            fields.non_negative_number(LAYOUT_DEPTH_KEY),
        )

    def _heap_piles(self, fields: LayoutFields) -> HeapPiles:
        return HeapPiles(
            fields.texts(LAYOUT_HEAPS_KEY),
            fields.bounded_integer(LAYOUT_PILES_KEY, 0, sys.maxsize),
            self._range(fields.section(LAYOUT_ROCKS_PER_PILE_KEY)),
            fields.non_negative_number(LAYOUT_RADIUS_KEY),
        )

    @staticmethod
    def _range(fields: LayoutFields) -> RockRange:
        lowest = fields.bounded_integer(LAYOUT_MIN_KEY, 0, sys.maxsize)
        return RockRange(lowest, fields.bounded_integer(LAYOUT_MAX_KEY, lowest, sys.maxsize))


class RocksWriter:
    def write(self, rocks: Rocks) -> dict[str, Any]:
        return {
            LAYOUT_SEED_KEY: rocks.seed,
            LAYOUT_PIECES_KEY: [
                {LAYOUT_NAME_KEY: piece.name, LAYOUT_SIZE_KEY: piece.size, LAYOUT_WEIGHT_KEY: piece.weight}
                for piece in rocks.pieces
            ],
            LAYOUT_CLEARANCE_KEY: rocks.clearance,
            LAYOUT_AREA_CLEARANCE_KEY: rocks.area_clearance,
            LAYOUT_SINK_KEY: rocks.sink,
            LAYOUT_SCALE_JITTER_KEY: rocks.scale_jitter,
            LAYOUT_TILT_KEY: rocks.tilt_degrees,
            LAYOUT_TOE_PILES_KEY: {
                LAYOUT_PIECES_KEY: list(rocks.toe_piles.pieces),
                LAYOUT_SPACING_KEY: rocks.toe_piles.spacing,
                LAYOUT_ROCKS_PER_PILE_KEY: self._range(rocks.toe_piles.rocks),
                LAYOUT_LENGTH_KEY: rocks.toe_piles.length,
                LAYOUT_STANDOFF_KEY: rocks.toe_piles.standoff,
                LAYOUT_DEPTH_KEY: rocks.toe_piles.depth,
            },
            LAYOUT_HEAP_PILES_KEY: {
                LAYOUT_HEAPS_KEY: list(rocks.heap_piles.heaps),
                LAYOUT_PILES_KEY: rocks.heap_piles.piles,
                LAYOUT_ROCKS_PER_PILE_KEY: self._range(rocks.heap_piles.rocks),
                LAYOUT_RADIUS_KEY: rocks.heap_piles.radius,
            },
            LAYOUT_FLOOR_ROCKS_KEY: rocks.floor_rocks,
            **self._foot_rubble(rocks.foot_rubble),
        }

    @staticmethod
    def _foot_rubble(rubble: FootRubble | None) -> dict[str, Any]:
        if rubble is None:
            return {}
        return {
            LAYOUT_FOOT_RUBBLE_KEY: {
                LAYOUT_PIECES_KEY: list(rubble.pieces),
                LAYOUT_COVERAGE_KEY: rubble.coverage,
                LAYOUT_STRETCH_KEY: rubble.stretch,
                LAYOUT_ROCKS_PER_METRE_KEY: rubble.rocks_per_metre,
                LAYOUT_DEPTH_KEY: rubble.depth,
            }
        }

    @staticmethod
    def _range(rocks: RockRange) -> dict[str, int]:
        return {LAYOUT_MIN_KEY: rocks.lowest, LAYOUT_MAX_KEY: rocks.highest}
