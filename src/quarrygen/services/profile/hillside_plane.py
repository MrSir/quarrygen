import numpy as np

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import Hillside


class HillsidePlane:
    def __init__(self, grade: float, uphill_direction: FloatArray, base_point: FloatArray) -> None:
        direction = np.asarray(uphill_direction, dtype=np.float64)
        self._grade = grade
        self._uphill = direction / np.linalg.norm(direction)
        self._base_point = np.asarray(base_point, dtype=np.float64)

    @classmethod
    def through_lowest_vertex(cls, hillside: Hillside, polyline: FloatArray) -> "HillsidePlane":
        direction = np.asarray(hillside.uphill_direction, dtype=np.float64)
        return cls(hillside.grade, direction, polyline[np.argmin(polyline @ direction)])

    def rise(self, points: FloatArray) -> FloatArray:
        offsets = np.asarray(points, dtype=np.float64) - self._base_point
        return np.asarray(self._grade * (offsets @ self._uphill), dtype=np.float64)
