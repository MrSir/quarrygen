from collections.abc import Sequence

import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING, ROCK_FOOTPRINT_RATIO
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.mask_distance import MaskDistance


class KeepOut:
    def __init__(self, mask: BoolArray, clearance: float, reach: float, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._distances = MaskDistance(spacing).evaluate(mask, clearance + reach + spacing)
        self._clearance = clearance
        self._spacing = spacing

    def allows(self, point: FloatArray, radius: float) -> bool:
        rows, columns = self._distances.shape
        column = int(np.clip(np.rint(point[0] / self._spacing), 0, columns - 1))
        row = int(np.clip(np.rint(point[1] / self._spacing), 0, rows - 1))
        return bool(self._distances[row, column] > radius + self._clearance + self._spacing)


class RockGround:
    def __init__(self, heights: FloatArray, keep_outs: Sequence[KeepOut], spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._sampler = GridSampler(heights, spacing)
        self._keep_outs = tuple(keep_outs)

    def allows(self, point: FloatArray, size: float) -> bool:
        return all(keep_out.allows(point, size * ROCK_FOOTPRINT_RATIO) for keep_out in self._keep_outs)

    def height(self, point: FloatArray, size: float) -> float:
        reach = size / 2.0
        offsets = np.array([[0.0, 0.0], [reach, 0.0], [-reach, 0.0], [0.0, reach], [0.0, -reach]])
        return float(np.min(self._sampler.sample(point + offsets)))
