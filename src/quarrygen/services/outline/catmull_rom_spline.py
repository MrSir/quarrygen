from abc import ABC, abstractmethod

import numpy as np

from quarrygen.constants import CENTRIPETAL_ALPHA, GEOMETRY_EPSILON
from quarrygen.services.geometry.arrays import FloatArray

SegmentPoints = tuple[FloatArray, FloatArray, FloatArray, FloatArray]


class CatmullRomSpline(ABC):
    def __init__(self, control_points: FloatArray, alpha: float = CENTRIPETAL_ALPHA) -> None:
        self._control_points = np.asarray(control_points, dtype=np.float64)
        self._alpha = alpha

    @property
    def control_points(self) -> FloatArray:
        return self._control_points

    @property
    @abstractmethod
    def segment_count(self) -> int: ...

    def evaluate(self, segment: int, fractions: FloatArray) -> FloatArray:
        p0, p1, p2, p3 = self._segment_points(segment)
        t1 = self._knot_interval(p0, p1)
        t2 = t1 + self._knot_interval(p1, p2)
        t3 = t2 + self._knot_interval(p2, p3)
        t = (t1 + np.asarray(fractions, dtype=np.float64) * (t2 - t1))[:, np.newaxis]
        a1 = self._blend(p0, p1, 0.0, t1, t)
        a2 = self._blend(p1, p2, t1, t2, t)
        a3 = self._blend(p2, p3, t2, t3, t)
        b1 = self._blend(a1, a2, 0.0, t2, t)
        b2 = self._blend(a2, a3, t1, t3, t)
        return self._blend(b1, b2, t1, t2, t)

    @abstractmethod
    def _segment_points(self, segment: int) -> SegmentPoints: ...

    def _knot_interval(self, start: FloatArray, end: FloatArray) -> float:
        return max(float(np.linalg.norm(end - start)) ** self._alpha, GEOMETRY_EPSILON)

    @staticmethod
    def _blend(start: FloatArray, end: FloatArray, start_knot: float, end_knot: float, t: FloatArray) -> FloatArray:
        weight = (t - start_knot) / (end_knot - start_knot)
        return (1.0 - weight) * start + weight * end
