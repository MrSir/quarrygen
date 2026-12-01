import math

import numpy as np

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import ShelfWidth, WideSpot


class ShelfWidthProfile:
    def __init__(self, shelf_width: ShelfWidth) -> None:
        self._shelf_width = shelf_width

    def evaluate(self, angles: FloatArray) -> FloatArray:
        narrow = np.ones_like(np.asarray(angles, dtype=np.float64))
        for spot in self._shelf_width.wide_spots:
            narrow = narrow * (1.0 - self._spot_weight(angles, spot))
        spread = self._shelf_width.max_width - self._shelf_width.min_width
        return self._shelf_width.min_width + spread * (1.0 - narrow)

    @staticmethod
    def _spot_weight(angles: FloatArray, spot: WideSpot) -> FloatArray:
        offset = np.mod(angles - math.radians(spot.angle_degrees) + math.pi, 2.0 * math.pi) - math.pi
        return np.exp(-np.square(offset / math.radians(spot.spread_degrees)))
