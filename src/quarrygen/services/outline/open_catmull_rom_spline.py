import numpy as np

from quarrygen.constants import CENTRIPETAL_ALPHA
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.outline.catmull_rom_spline import CatmullRomSpline, SegmentPoints


class OpenCatmullRomSpline(CatmullRomSpline):
    def __init__(self, control_points: FloatArray, alpha: float = CENTRIPETAL_ALPHA) -> None:
        super().__init__(control_points, alpha)
        if len(self._control_points) < 2 or not np.isfinite(self._control_points).all():
            raise ValueError("an open spline needs at least 2 finite control points")

    @property
    def segment_count(self) -> int:
        return len(self._control_points) - 1

    def _segment_points(self, segment: int) -> SegmentPoints:
        points = self._control_points
        padded = np.vstack([2.0 * points[0] - points[1], points, 2.0 * points[-1] - points[-2]])
        return padded[segment], padded[segment + 1], padded[segment + 2], padded[segment + 3]
