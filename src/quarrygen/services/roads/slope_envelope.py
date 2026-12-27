import math

import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.relief import relief


class SlopeEnvelope:
    def __init__(self, slope: float, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._slope = slope
        self._spacing = spacing

    def limit(self, terrain: FloatArray, shaped: FloatArray, fixed: BoolArray) -> FloatArray:
        if not fixed.any():
            return shaped
        reach = math.ceil(relief(terrain, shaped) / (self._slope * self._spacing))
        highest = self._spread(np.where(fixed, terrain, np.inf), reach)
        lowest = -self._spread(np.where(fixed, -terrain, np.inf), reach)
        filled = np.maximum(terrain, np.minimum(shaped, highest))
        cut = np.minimum(terrain, np.maximum(shaped, lowest))
        return np.asarray(np.where(shaped > terrain, filled, cut), dtype=np.float64)

    def _spread(self, heights: FloatArray, reach: int) -> FloatArray:
        spread = heights
        for _ in range(reach):
            grown = self._grow(spread)
            if np.array_equal(grown, spread):
                return spread
            spread = grown
        return spread

    def _grow(self, heights: FloatArray) -> FloatArray:
        rows, columns = heights.shape
        padded = np.pad(heights, 1, constant_values=np.inf)
        grown = heights
        for row in range(3):
            for column in range(3):
                rise = self._slope * self._spacing * math.hypot(row - 1, column - 1)
                grown = np.minimum(grown, padded[row : row + rows, column : column + columns] + rise)
        return grown
