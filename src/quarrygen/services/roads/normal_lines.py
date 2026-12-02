import math
from collections.abc import Callable

import numpy as np

from quarrygen.constants import LINE_SEARCH_ITERATIONS
from quarrygen.services.geometry.arrays import FloatArray, IndexArray
from quarrygen.services.geometry.polygon import polar_angles


class NormalLines:
    def __init__(self, polyline: FloatArray) -> None:
        anchors = np.asarray(polyline, dtype=np.float64)[:-1]
        tangents = np.roll(anchors, -1, axis=0) - np.roll(anchors, 1, axis=0)
        left = np.stack([-tangents[:, 1], tangents[:, 0]], axis=-1) / np.linalg.norm(tangents, axis=1)[:, np.newaxis]
        self._counterclockwise = self._signed_area(anchors) > 0.0
        self._anchors = anchors
        self._inward = left if self._counterclockwise else -left

    @property
    def count(self) -> int:
        return len(self._anchors)

    def points(self, indices: IndexArray, offsets: FloatArray) -> FloatArray:
        return np.asarray(self._anchors[indices] + self._inward[indices] * offsets[:, np.newaxis], dtype=np.float64)

    def index_at_angle(self, angle_degrees: float, centre: FloatArray) -> int:
        offsets = polar_angles(self._anchors, centre) - math.radians(angle_degrees)
        return int(np.argmin(np.abs(np.mod(offsets + math.pi, 2.0 * math.pi) - math.pi)))

    def walk(self, start: int, count: int, clockwise: bool) -> IndexArray:
        step = 1 if clockwise != self._counterclockwise else -1
        return np.asarray(np.mod(start + step * np.arange(count), self.count), dtype=np.intp)

    def ring(self) -> IndexArray:
        return np.asarray(np.append(np.arange(self.count), 0), dtype=np.intp)

    @staticmethod
    def _signed_area(anchors: FloatArray) -> float:
        following = np.roll(anchors, -1, axis=0)
        return float(np.sum(anchors[:, 0] * following[:, 1] - following[:, 0] * anchors[:, 1]) / 2.0)


class NormalLineSearch:
    def __init__(self, lines: NormalLines, iterations: int = LINE_SEARCH_ITERATIONS) -> None:
        self._lines = lines
        self._iterations = iterations

    def solve(
        self,
        field: Callable[[FloatArray], FloatArray],
        indices: IndexArray,
        lowest: FloatArray,
        highest: FloatArray,
    ) -> FloatArray:
        low = np.array(lowest, dtype=np.float64)
        high = np.array(highest, dtype=np.float64)
        for _ in range(self._iterations):
            middle = (low + high) / 2.0
            below = field(self._lines.points(indices, middle)) < 0.0
            low = np.where(below, middle, low)
            high = np.where(below, high, middle)
        return (low + high) / 2.0
