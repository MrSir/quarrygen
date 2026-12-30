import math

import numpy as np

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import RockGarden


class RockGardenFrame:
    def __init__(self, garden: RockGarden) -> None:
        self._garden = garden
        angle = math.radians(garden.angle_degrees)
        self._axes = np.array([[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]])
        self.half_size = np.array([garden.length, garden.width]) / 2.0

    def to_map(self, local: FloatArray) -> FloatArray:
        return np.asarray(np.array(self._garden.centre) + local @ self._axes, dtype=np.float64)

    def insets(self, points: FloatArray) -> FloatArray:
        return self.local_insets((points - np.array(self._garden.centre)) @ self._axes.T)

    def local_insets(self, local: FloatArray) -> FloatArray:
        return np.asarray((self.half_size - np.abs(local)).min(axis=-1), dtype=np.float64)

    def depth_shares(self, insets: FloatArray) -> FloatArray:
        return np.asarray(np.clip(insets / self._garden.side_width, 0.0, 1.0), dtype=np.float64)
