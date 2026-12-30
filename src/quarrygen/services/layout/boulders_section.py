from typing import Any

from quarrygen.constants import (
    BOULDER_AXES,
    BOULDER_MAX_COUNT,
    BOULDER_MAX_HALF_EXTENT,
    BOULDER_MAX_OVERLAP,
    BOULDER_MAX_SIZE,
    BOULDER_MAX_TOP,
    BOULDER_MIN_HALF_EXTENT,
    BOULDER_MIN_SIZE,
    LAYOUT_HALF_EXTENTS_KEY,
    LAYOUT_MAX_COUNT_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_OVERLAP_KEY,
    LAYOUT_PIECES_KEY,
    LAYOUT_SEED_KEY,
    LAYOUT_SIZE_KEY,
    LAYOUT_TOP_KEY,
    LAYOUT_WEIGHT_KEY,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import BoulderFill, BoulderPiece


class BouldersReader:
    def read(self, fields: LayoutFields, depth: float) -> BoulderFill:
        return BoulderFill(
            fields.integer(LAYOUT_SEED_KEY),
            self._pieces(fields),
            self._range(fields, LAYOUT_SIZE_KEY, BOULDER_MIN_SIZE, BOULDER_MAX_SIZE),
            self._range(fields, LAYOUT_TOP_KEY, -depth, BOULDER_MAX_TOP),
            fields.number_between(LAYOUT_OVERLAP_KEY, 0.0, BOULDER_MAX_OVERLAP),
            fields.bounded_integer(LAYOUT_MAX_COUNT_KEY, 1, BOULDER_MAX_COUNT),
        )

    def _pieces(self, fields: LayoutFields) -> tuple[BoulderPiece, ...]:
        pieces = tuple(
            BoulderPiece(
                piece.text(LAYOUT_NAME_KEY), self._half_extents(piece), piece.positive_number(LAYOUT_WEIGHT_KEY)
            )
            for piece in fields.sections(LAYOUT_PIECES_KEY)
        )
        if not pieces:
            raise LayoutFormatError(fields.child_path(LAYOUT_PIECES_KEY), "must not be empty")
        fields.check_unique(LAYOUT_PIECES_KEY, tuple(piece.name for piece in pieces))
        fields.check_total_weight(LAYOUT_PIECES_KEY, tuple(piece.weight for piece in pieces))
        return pieces

    @staticmethod
    def _half_extents(piece: LayoutFields) -> tuple[float, float, float]:
        length, width, height = piece.numbers(LAYOUT_HALF_EXTENTS_KEY, BOULDER_AXES)
        if not all(BOULDER_MIN_HALF_EXTENT <= value <= BOULDER_MAX_HALF_EXTENT for value in (length, width, height)):
            raise LayoutFormatError(
                piece.child_path(LAYOUT_HALF_EXTENTS_KEY),
                f"values must be between {BOULDER_MIN_HALF_EXTENT} and {BOULDER_MAX_HALF_EXTENT}, "
                f"are {[length, width, height]}",
            )
        return length, width, height

    @staticmethod
    def _range(fields: LayoutFields, key: str, lowest: float, highest: float) -> tuple[float, float]:
        low, high = fields.pair(key)
        if not lowest <= low < high <= highest:
            raise LayoutFormatError(
                fields.child_path(key), f"must rise and lie between {lowest} and {highest}, is {[low, high]}"
            )
        return low, high


class BouldersWriter:
    def write(self, fill: BoulderFill) -> dict[str, Any]:
        return {
            LAYOUT_SEED_KEY: fill.seed,
            LAYOUT_PIECES_KEY: [
                {
                    LAYOUT_NAME_KEY: piece.name,
                    LAYOUT_HALF_EXTENTS_KEY: list(piece.half_extents),
                    LAYOUT_WEIGHT_KEY: piece.weight,
                }
                for piece in fill.pieces
            ],
            LAYOUT_SIZE_KEY: list(fill.size),
            LAYOUT_TOP_KEY: list(fill.top),
            LAYOUT_OVERLAP_KEY: fill.overlap,
            LAYOUT_MAX_COUNT_KEY: fill.max_count,
        }
