from typing import Any

from quarrygen.constants import (
    BENCH_COUNT,
    LANDSCAPE_MAX_FACE_SLOPE,
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_BENCH_HEIGHTS_KEY,
    LAYOUT_EXTRA_WIDTH_KEY,
    LAYOUT_FACE_ROUNDING_KEY,
    LAYOUT_FACE_SLOPE_KEY,
    LAYOUT_FLOOR_HEIGHT_KEY,
    LAYOUT_MAX_KEY,
    LAYOUT_MIN_KEY,
    LAYOUT_SHELF_WIDTH_KEY,
    LAYOUT_SPREAD_DEGREES_KEY,
    LAYOUT_WIDE_SPOTS_KEY,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import ShelfWidth, Terrace, WideSpot


class TerraceReader:
    def read(self, fields: LayoutFields) -> Terrace:
        upper, lower = fields.positive_numbers(LAYOUT_BENCH_HEIGHTS_KEY, BENCH_COUNT)
        face_slope = self._face_slope(fields)
        face_rounding = fields.non_negative_number(LAYOUT_FACE_ROUNDING_KEY)
        self._check_rounding_fits_faces(fields, face_rounding, min(upper, lower) / face_slope)
        shelf_width = self._shelf_width(fields.section(LAYOUT_SHELF_WIDTH_KEY), face_rounding)
        return Terrace(fields.number(LAYOUT_FLOOR_HEIGHT_KEY), (upper, lower), face_slope, face_rounding, shelf_width)

    @staticmethod
    def _face_slope(fields: LayoutFields) -> float:
        face_slope = fields.positive_number(LAYOUT_FACE_SLOPE_KEY)
        if face_slope > LANDSCAPE_MAX_FACE_SLOPE:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_FACE_SLOPE_KEY),
                f"must be at most {LANDSCAPE_MAX_FACE_SLOPE}, is {face_slope}",
            )
        return face_slope

    @staticmethod
    def _check_rounding_fits_faces(fields: LayoutFields, face_rounding: float, narrowest_face: float) -> None:
        if 2.0 * face_rounding >= narrowest_face:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_FACE_ROUNDING_KEY),
                f"must be less than half the narrowest face width ({narrowest_face:.2f} m), is {face_rounding}",
            )

    def _shelf_width(self, fields: LayoutFields, face_rounding: float) -> ShelfWidth:
        min_width = fields.positive_number(LAYOUT_MIN_KEY)
        max_width = fields.positive_number(LAYOUT_MAX_KEY)
        if max_width < min_width:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_MAX_KEY), f"must be at least min ({min_width}), is {max_width}"
            )
        if min_width < 2.0 * face_rounding:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_MIN_KEY),
                f"must be at least twice the face rounding ({2.0 * face_rounding}), is {min_width}",
            )
        wide_spots = tuple(self._wide_spot(spot) for spot in fields.sections(LAYOUT_WIDE_SPOTS_KEY))
        return ShelfWidth(min_width, max_width, wide_spots)

    @staticmethod
    def _wide_spot(fields: LayoutFields) -> WideSpot:
        return WideSpot(
            fields.number(LAYOUT_ANGLE_DEGREES_KEY),
            fields.positive_number(LAYOUT_SPREAD_DEGREES_KEY),
            fields.optional_non_negative_number(LAYOUT_EXTRA_WIDTH_KEY, 0.0),
        )


class TerraceWriter:
    def write(self, terrace: Terrace) -> dict[str, Any]:
        return {
            LAYOUT_FLOOR_HEIGHT_KEY: terrace.floor_height,
            LAYOUT_BENCH_HEIGHTS_KEY: list(terrace.bench_heights),
            LAYOUT_FACE_SLOPE_KEY: terrace.face_slope,
            LAYOUT_FACE_ROUNDING_KEY: terrace.face_rounding,
            LAYOUT_SHELF_WIDTH_KEY: self._shelf_width(terrace.shelf_width),
        }

    @staticmethod
    def _shelf_width(shelf_width: ShelfWidth) -> dict[str, Any]:
        return {
            LAYOUT_MIN_KEY: shelf_width.min_width,
            LAYOUT_MAX_KEY: shelf_width.max_width,
            LAYOUT_WIDE_SPOTS_KEY: [TerraceWriter._wide_spot(spot) for spot in shelf_width.wide_spots],
        }

    @staticmethod
    def _wide_spot(spot: WideSpot) -> dict[str, Any]:
        values: dict[str, Any] = {
            LAYOUT_ANGLE_DEGREES_KEY: spot.angle_degrees,
            LAYOUT_SPREAD_DEGREES_KEY: spot.spread_degrees,
        }
        if spot.extra_width > 0.0:
            values[LAYOUT_EXTRA_WIDTH_KEY] = spot.extra_width
        return values
