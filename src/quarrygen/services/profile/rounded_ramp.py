import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON
from quarrygen.services.geometry.arrays import FloatArray


class RoundedRamp:
    def __init__(self, rounding: float) -> None:
        self._rounding = rounding

    @property
    def rounding(self) -> float:
        return self._rounding

    def evaluate(self, positions: FloatArray, starts: FloatArray, ends: FloatArray) -> FloatArray:
        if self._rounding <= GEOMETRY_EPSILON:
            return np.clip((positions - starts) / (ends - starts), 0.0, 1.0)
        upper = self._integral(positions + self._rounding, starts, ends)
        lower = self._integral(positions - self._rounding, starts, ends)
        return (upper - lower) / (2.0 * self._rounding)

    @staticmethod
    def _integral(positions: FloatArray, starts: FloatArray, ends: FloatArray) -> FloatArray:
        inside = np.clip(positions, starts, ends) - starts
        return inside * inside / (2.0 * (ends - starts)) + np.maximum(positions - ends, 0.0)
