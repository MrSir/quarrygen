import math

import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import BoolArray, FloatArray


class MaskDistance:
    def __init__(self, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._spacing = spacing

    def evaluate(self, mask: BoolArray, reach: float) -> FloatArray:
        distances = np.where(mask, 0.0, np.inf)
        grown = np.array(mask, dtype=np.bool_)
        for step in range(1, math.ceil(reach / self._spacing) + 1):
            grown = self._dilate(grown)
            distances = np.where(grown & np.isinf(distances), step * self._spacing, distances)
        return np.asarray(distances, dtype=np.float64)

    @staticmethod
    def _dilate(mask: BoolArray) -> BoolArray:
        rows, columns = mask.shape
        padded = np.pad(mask, 1)
        shifted = [padded[row : row + rows, column : column + columns] for row in range(3) for column in range(3)]
        return np.asarray(np.stack(shifted).any(axis=0), dtype=np.bool_)
