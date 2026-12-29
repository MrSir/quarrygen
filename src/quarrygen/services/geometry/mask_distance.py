import math

import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import BoolArray, FloatArray


def grid_steps(reach: float, spacing: float, shape: tuple[int, ...]) -> int:
    return math.ceil(min(reach / spacing, max(shape)))


class MaskDistance:
    def __init__(self, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._spacing = spacing

    def evaluate(self, mask: BoolArray, reach: float) -> FloatArray:
        distances = np.where(mask, 0.0, np.inf)
        grown = np.array(mask, dtype=np.bool_)
        for step in range(1, grid_steps(reach, self._spacing, mask.shape) + 1):
            grown = self._dilate(grown)
            distances = np.where(grown & np.isinf(distances), step * self._spacing, distances)
        return np.asarray(distances, dtype=np.float64)

    @staticmethod
    def _dilate(mask: BoolArray) -> BoolArray:
        rows, columns = mask.shape
        padded = np.pad(mask, 1)
        shifted = [padded[row : row + rows, column : column + columns] for row in range(3) for column in range(3)]
        return np.asarray(np.stack(shifted).any(axis=0), dtype=np.bool_)


class SmoothMaskDistance:
    def __init__(self, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._spacing = spacing

    def evaluate(self, mask: BoolArray, reach: float) -> FloatArray:
        steps = grid_steps(reach, self._spacing, mask.shape)
        squares = np.where(mask, 0.0, np.inf)
        for axis in range(mask.ndim):
            squares = self._spread(squares, axis, steps)
        return np.asarray(np.sqrt(squares) * self._spacing, dtype=np.float64)

    @staticmethod
    def _spread(squares: FloatArray, axis: int, steps: int) -> FloatArray:
        lines = np.moveaxis(squares, axis, 0)
        count = len(lines)
        spread = np.array(lines)
        for step in range(1, min(steps, count - 1) + 1):
            spread[step:] = np.minimum(spread[step:], lines[: count - step] + step * step)
            spread[: count - step] = np.minimum(spread[: count - step], lines[step:] + step * step)
        return np.moveaxis(spread, 0, axis)
