import math

import numpy as np

from quarrygen.services.geometry.arrays import FloatArray


def angle_spot_weight(angles: FloatArray, angle_degrees: float, spread_degrees: float) -> FloatArray:
    offset = np.mod(angles - math.radians(angle_degrees) + math.pi, 2.0 * math.pi) - math.pi
    return np.asarray(np.exp(-np.square(offset / math.radians(spread_degrees))), dtype=np.float64)
