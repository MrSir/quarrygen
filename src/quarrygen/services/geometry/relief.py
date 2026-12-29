import numpy as np

from quarrygen.services.geometry.arrays import FloatArray


def relief(*heights: FloatArray) -> float:
    return max(float(np.max(values)) for values in heights) - min(float(np.min(values)) for values in heights)
