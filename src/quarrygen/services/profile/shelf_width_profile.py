import numpy as np

from quarrygen.services.geometry.angle_spot import angle_spot_weight
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import ShelfWidth


class ShelfWidthProfile:
    def __init__(self, shelf_width: ShelfWidth) -> None:
        self._shelf_width = shelf_width

    def evaluate(self, angles: FloatArray) -> FloatArray:
        narrow = np.ones_like(np.asarray(angles, dtype=np.float64))
        extra = np.zeros_like(narrow)
        for spot in self._shelf_width.wide_spots:
            weight = angle_spot_weight(angles, spot.angle_degrees, spot.spread_degrees)
            narrow = narrow * (1.0 - weight)
            extra = extra + spot.extra_width * weight
        spread = self._shelf_width.max_width - self._shelf_width.min_width
        return np.asarray(self._shelf_width.min_width + spread * (1.0 - narrow) + extra, dtype=np.float64)
