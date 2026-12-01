import math
from collections.abc import Sequence

import numpy as np

from quarrygen.constants import OUTLINE_SAMPLE_SPACING, SPLINE_LENGTH_OVERSAMPLING
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import Point2
from quarrygen.services.outline.closed_catmull_rom_spline import ClosedCatmullRomSpline


class OutlineSampler:
    def __init__(self, spacing: float = OUTLINE_SAMPLE_SPACING, oversampling: int = SPLINE_LENGTH_OVERSAMPLING) -> None:
        self._spacing = spacing
        self._oversampling = oversampling

    def sample(self, spline: ClosedCatmullRomSpline) -> FloatArray:
        segments = [self._sample_segment(spline, segment) for segment in range(spline.segment_count)]
        return np.vstack([*segments, spline.control_points[:1]])

    def _sample_segment(self, spline: ClosedCatmullRomSpline, segment: int) -> FloatArray:
        dense_fractions = self._dense_fractions(spline, segment)
        distances = self._cumulative_lengths(spline.evaluate(segment, dense_fractions))
        targets = np.linspace(0.0, distances[-1], self._span_count(distances[-1]), endpoint=False)
        return spline.evaluate(segment, np.interp(targets, distances, dense_fractions))

    def _dense_fractions(self, spline: ClosedCatmullRomSpline, segment: int) -> FloatArray:
        coarse = spline.evaluate(segment, np.linspace(0.0, 1.0, self._oversampling + 1))
        dense_count = self._span_count(self._cumulative_lengths(coarse)[-1]) * self._oversampling
        return np.linspace(0.0, 1.0, dense_count + 1)

    def _span_count(self, length: float) -> int:
        return max(1, math.ceil(length / self._spacing))

    @staticmethod
    def _cumulative_lengths(points: FloatArray) -> FloatArray:
        return np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))))


def sample_outline(control_points: Sequence[Point2], spacing: float = OUTLINE_SAMPLE_SPACING) -> FloatArray:
    return OutlineSampler(spacing).sample(ClosedCatmullRomSpline(np.asarray(control_points, dtype=np.float64)))
