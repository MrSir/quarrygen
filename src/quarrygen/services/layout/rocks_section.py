import sys
from typing import Any

from quarrygen.constants import (
    LAYOUT_AREA_CLEARANCE_KEY,
    LAYOUT_CLEARANCE_KEY,
    LAYOUT_DEPTH_KEY,
    LAYOUT_FLOOR_ROCKS_KEY,
    LAYOUT_HEAP_PILES_KEY,
    LAYOUT_HEAPS_KEY,
    LAYOUT_LENGTH_KEY,
    LAYOUT_MAX_KEY,
    LAYOUT_MIN_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_PIECES_KEY,
    LAYOUT_PILES_KEY,
    LAYOUT_RADIUS_KEY,
    LAYOUT_ROCKS_PER_PILE_KEY,
    LAYOUT_SCALE_JITTER_KEY,
    LAYOUT_SEED_KEY,
    LAYOUT_SINK_KEY,
    LAYOUT_SIZE_KEY,
    LAYOUT_SPACING_KEY,
    LAYOUT_STANDOFF_KEY,
    LAYOUT_TILT_KEY,
    LAYOUT_TOE_PILES_KEY,
    LAYOUT_WEIGHT_KEY,
    ROCK_TILT_LIMIT_DEGREES,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import HeapPiles, RockPiece, RockRange, Rocks, ToePiles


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
        return Rocks(
            fields.integer(LAYOUT_SEED_KEY),
            pieces,
            fields.non_negative_number(LAYOUT_CLEARANCE_KEY),
            fields.non_negative_number(LAYOUT_AREA_CLEARANCE_KEY),
            fields.non_negative_number(LAYOUT_SINK_KEY),
            scale_jitter,
            tilt,
            self._toe_piles(fields.section(LAYOUT_TOE_PILES_KEY), tuple(piece.name for piece in pieces)),
            self._heap_piles(fields.section(LAYOUT_HEAP_PILES_KEY)),
            fields.bounded_integer(LAYOUT_FLOOR_ROCKS_KEY, 0, sys.maxsize),
        )

    @staticmethod
    def _pieces(fields: LayoutFields) -> tuple[RockPiece, ...]:
        pieces = tuple(
            RockPiece(
                piece.text(LAYOUT_NAME_KEY),
                piece.positive_number(LAYOUT_SIZE_KEY),
                piece.positive_number(LAYOUT_WEIGHT_KEY),
            )
            for piece in fields.sections(LAYOUT_PIECES_KEY)
        )
        if not pieces:
            raise LayoutFormatError(fields.child_path(LAYOUT_PIECES_KEY), "must not be empty")
        fields.check_unique(LAYOUT_PIECES_KEY, tuple(piece.name for piece in pieces))
        fields.check_total_weight(LAYOUT_PIECES_KEY, tuple(piece.weight for piece in pieces))
        return pieces

    def _toe_piles(self, fields: LayoutFields, known: tuple[str, ...]) -> ToePiles:
        pieces = fields.texts(LAYOUT_PIECES_KEY)
        unknown = [name for name in pieces if name not in known]
        if unknown:
            raise LayoutFormatError(fields.child_path(LAYOUT_PIECES_KEY), f"has no rock pieces {unknown}")
        return ToePiles(
            pieces,
            fields.positive_number(LAYOUT_SPACING_KEY),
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
        }

    @staticmethod
    def _range(rocks: RockRange) -> dict[str, int]:
        return {LAYOUT_MIN_KEY: rocks.lowest, LAYOUT_MAX_KEY: rocks.highest}
