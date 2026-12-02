import math

import numpy as np

from quarrygen.constants import ROAD_PATH_SMOOTHING_LENGTH, ROAD_SAMPLE_SPACING
from quarrygen.services.geometry.arrays import FloatArray, IndexArray
from quarrygen.services.geometry.polyline import MovingAverage, resample_polyline
from quarrygen.services.roads.normal_lines import NormalLines


class RoadPaths:
    def __init__(
        self,
        lines: NormalLines,
        spacing: float = ROAD_SAMPLE_SPACING,
        smoothing_length: float = ROAD_PATH_SMOOTHING_LENGTH,
    ) -> None:
        self._lines = lines
        self._spacing = spacing
        self._smoother = MovingAverage(math.ceil(smoothing_length / spacing))

    @property
    def spacing(self) -> float:
        return self._spacing

    def ring(self, offsets: FloatArray) -> FloatArray:
        path = self._lines.points(self._lines.ring(), np.append(offsets, offsets[0]))
        return self._smoother.closed(resample_polyline(path, self._spacing))

    def open(self, indices: IndexArray, offsets: FloatArray) -> FloatArray:
        return self.polyline(self._lines.points(indices, offsets))

    def polyline(self, points: FloatArray) -> FloatArray:
        return self._smoother.open(resample_polyline(points, self._spacing))
