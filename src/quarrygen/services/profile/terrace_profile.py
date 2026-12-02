from dataclasses import dataclass

import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.profile.rounded_ramp import RoundedRamp


@dataclass(frozen=True)
class FaceSpans:
    upper_start: FloatArray
    upper_end: FloatArray
    lower_start: FloatArray
    lower_end: FloatArray


@dataclass(frozen=True)
class EdgeDepths:
    upper: FloatArray
    lower: FloatArray

    def face(self, index: int) -> FloatArray:
        return (self.upper, self.lower)[index]


class TerraceProfile:
    def __init__(self, face_slope: float, ramp: RoundedRamp) -> None:
        self._face_slope = face_slope
        self._ramp = ramp

    def height(
        self,
        distance: FloatArray,
        shelf_widths: FloatArray,
        upper_bench: FloatArray,
        lower_bench: FloatArray,
    ) -> FloatArray:
        depth = -np.asarray(distance, dtype=np.float64)
        spans = self.face_spans(shelf_widths, upper_bench, lower_bench)
        upper_drop = upper_bench * self._ramp.evaluate(depth, spans.upper_start, spans.upper_end)
        lower_drop = lower_bench * self._ramp.evaluate(depth, spans.lower_start, spans.lower_end)
        return np.asarray(upper_bench + lower_bench - upper_drop - lower_drop, dtype=np.float64)

    def face_weight(
        self,
        distance: FloatArray,
        shelf_widths: FloatArray,
        upper_bench: FloatArray,
        lower_bench: FloatArray,
    ) -> FloatArray:
        depth = -np.asarray(distance, dtype=np.float64)
        spans = self.face_spans(shelf_widths, upper_bench, lower_bench)
        return np.maximum(
            self._mid_face_weight(depth, spans.upper_start, spans.upper_end),
            self._mid_face_weight(depth, spans.lower_start, spans.lower_end),
        )

    def terrace_coordinate(
        self,
        distance: FloatArray,
        shelf_widths: FloatArray,
        upper_bench: FloatArray,
        lower_bench: FloatArray,
    ) -> FloatArray:
        depth = -np.asarray(distance, dtype=np.float64)
        spans = self.face_spans(shelf_widths, upper_bench, lower_bench)
        rounding = self._ramp.rounding
        knots = (
            spans.upper_start - rounding,
            spans.upper_end + rounding,
            spans.lower_start - rounding,
            spans.lower_end + rounding,
        )
        coordinate = (depth - knots[0]) / (knots[1] - knots[0])
        for index in range(1, len(knots) - 1):
            segment = index + (depth - knots[index]) / (knots[index + 1] - knots[index])
            coordinate = np.where(depth >= knots[index], segment, coordinate)
        return np.asarray(coordinate, dtype=np.float64)

    def edge_depths(
        self,
        distance: FloatArray,
        shelf_widths: FloatArray,
        upper_bench: FloatArray,
        lower_bench: FloatArray,
    ) -> EdgeDepths:
        depth = -np.asarray(distance, dtype=np.float64)
        spans = self.face_spans(shelf_widths, upper_bench, lower_bench)
        rounding = self._ramp.rounding
        return EdgeDepths(depth - (spans.upper_start - rounding), depth - (spans.lower_start - rounding))

    def face_spans(self, shelf_widths: FloatArray, upper_bench: FloatArray, lower_bench: FloatArray) -> FaceSpans:
        upper_start = np.full_like(shelf_widths, self._ramp.rounding)
        upper_end = upper_start + np.maximum(upper_bench, GEOMETRY_EPSILON) / self._face_slope
        lower_start = upper_end + shelf_widths
        return FaceSpans(
            upper_start,
            upper_end,
            lower_start,
            lower_start + np.maximum(lower_bench, GEOMETRY_EPSILON) / self._face_slope,
        )

    @staticmethod
    def _mid_face_weight(depth: FloatArray, starts: FloatArray, ends: FloatArray) -> FloatArray:
        fraction = np.clip((depth - starts) / (ends - starts), 0.0, 1.0)
        return 4.0 * fraction * (1.0 - fraction)


def terrace_height(
    distance: FloatArray,
    shelf_widths: FloatArray,
    bench_heights: tuple[FloatArray, FloatArray],
    face_slope: float,
    face_rounding: float,
) -> FloatArray:
    return TerraceProfile(face_slope, RoundedRamp(face_rounding)).height(distance, shelf_widths, *bench_heights)
