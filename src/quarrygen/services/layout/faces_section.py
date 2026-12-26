from typing import Any

from quarrygen.constants import (
    LAYOUT_BOTTOM_SETBACK_KEY,
    LAYOUT_CLEARANCE_KEY,
    LAYOUT_CORNER_THRESHOLD_KEY,
    LAYOUT_IN_CORNER_PIECE_KEY,
    LAYOUT_LEAN_JITTER_KEY,
    LAYOUT_LIP_STANDOFF_KEY,
    LAYOUT_MAX_HOVER_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_OUT_CORNER_PIECE_KEY,
    LAYOUT_OVERLAP_KEY,
    LAYOUT_PIECE_HEIGHT_KEY,
    LAYOUT_PIECE_WIDTH_KEY,
    LAYOUT_SCALE_JITTER_KEY,
    LAYOUT_SEED_KEY,
    LAYOUT_SINK_KEY,
    LAYOUT_STRAIGHT_PIECES_KEY,
    LAYOUT_TOE_STANDOFF_KEY,
    LAYOUT_TOE_WALL_HEIGHT_KEY,
    LAYOUT_TOE_WALL_STANDOFF_KEY,
    LAYOUT_TUCK_KEY,
    LAYOUT_WEIGHT_KEY,
    LAYOUT_YAW_JITTER_KEY,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import CutFaces, FacePiece


class CutFacesReader:
    def read(self, fields: LayoutFields) -> CutFaces:
        width = fields.positive_number(LAYOUT_PIECE_WIDTH_KEY)
        overlap = fields.non_negative_number(LAYOUT_OVERLAP_KEY)
        if overlap >= width:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_OVERLAP_KEY), f"must be less than the piece width {width}, is {overlap}"
            )
        scale_jitter = fields.non_negative_number(LAYOUT_SCALE_JITTER_KEY)
        if scale_jitter >= 1.0:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_SCALE_JITTER_KEY), f"must be less than 1, is {scale_jitter}"
            )
        return CutFaces(
            fields.integer(LAYOUT_SEED_KEY),
            self._straight_pieces(fields),
            fields.text(LAYOUT_IN_CORNER_PIECE_KEY),
            fields.text(LAYOUT_OUT_CORNER_PIECE_KEY),
            width,
            fields.positive_number(LAYOUT_PIECE_HEIGHT_KEY),
            overlap,
            fields.non_negative_number(LAYOUT_TOE_STANDOFF_KEY),
            fields.number(LAYOUT_LIP_STANDOFF_KEY),
            fields.non_negative_number(LAYOUT_SINK_KEY),
            fields.non_negative_number(LAYOUT_TUCK_KEY),
            fields.non_negative_number(LAYOUT_BOTTOM_SETBACK_KEY),
            fields.positive_number(LAYOUT_MAX_HOVER_KEY),
            fields.non_negative_number(LAYOUT_CLEARANCE_KEY),
            fields.positive_number(LAYOUT_CORNER_THRESHOLD_KEY),
            fields.non_negative_number(LAYOUT_YAW_JITTER_KEY),
            fields.non_negative_number(LAYOUT_LEAN_JITTER_KEY),
            scale_jitter,
            fields.non_negative_number(LAYOUT_TOE_WALL_HEIGHT_KEY) if fields.has(LAYOUT_TOE_WALL_HEIGHT_KEY) else 0.0,
            fields.non_negative_number(LAYOUT_TOE_WALL_STANDOFF_KEY)
            if fields.has(LAYOUT_TOE_WALL_STANDOFF_KEY)
            else 0.0,
        )

    @staticmethod
    def _straight_pieces(fields: LayoutFields) -> tuple[FacePiece, ...]:
        pieces = tuple(
            FacePiece(piece.text(LAYOUT_NAME_KEY), piece.positive_number(LAYOUT_WEIGHT_KEY))
            for piece in fields.sections(LAYOUT_STRAIGHT_PIECES_KEY)
        )
        if not pieces:
            raise LayoutFormatError(fields.child_path(LAYOUT_STRAIGHT_PIECES_KEY), "must not be empty")
        fields.check_unique(LAYOUT_STRAIGHT_PIECES_KEY, tuple(piece.name for piece in pieces))
        fields.check_total_weight(LAYOUT_STRAIGHT_PIECES_KEY, tuple(piece.weight for piece in pieces))
        return pieces


class CutFacesWriter:
    def write(self, faces: CutFaces) -> dict[str, Any]:
        section = {
            LAYOUT_SEED_KEY: faces.seed,
            LAYOUT_STRAIGHT_PIECES_KEY: [
                {LAYOUT_NAME_KEY: piece.name, LAYOUT_WEIGHT_KEY: piece.weight} for piece in faces.straight_pieces
            ],
            LAYOUT_IN_CORNER_PIECE_KEY: faces.in_corner_piece,
            LAYOUT_OUT_CORNER_PIECE_KEY: faces.out_corner_piece,
            LAYOUT_PIECE_WIDTH_KEY: faces.piece_width,
            LAYOUT_PIECE_HEIGHT_KEY: faces.piece_height,
            LAYOUT_OVERLAP_KEY: faces.overlap,
            LAYOUT_TOE_STANDOFF_KEY: faces.toe_standoff,
            LAYOUT_LIP_STANDOFF_KEY: faces.lip_standoff,
            LAYOUT_SINK_KEY: faces.sink,
            LAYOUT_TUCK_KEY: faces.tuck,
            LAYOUT_BOTTOM_SETBACK_KEY: faces.bottom_setback,
            LAYOUT_MAX_HOVER_KEY: faces.max_hover,
            LAYOUT_CLEARANCE_KEY: faces.clearance,
            LAYOUT_CORNER_THRESHOLD_KEY: faces.corner_threshold_degrees,
            LAYOUT_YAW_JITTER_KEY: faces.yaw_jitter_degrees,
            LAYOUT_LEAN_JITTER_KEY: faces.lean_jitter_degrees,
            LAYOUT_SCALE_JITTER_KEY: faces.scale_jitter,
        }
        if not faces.toe_wall_height:
            return section
        return {
            **section,
            LAYOUT_TOE_WALL_HEIGHT_KEY: faces.toe_wall_height,
            LAYOUT_TOE_WALL_STANDOFF_KEY: faces.toe_wall_standoff,
        }
