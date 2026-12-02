import numpy as np

from quarrygen.services.geometry.arrays import FloatArray


def cosine_falloff(fractions: FloatArray) -> FloatArray:
    return np.asarray(0.5 * (1.0 + np.cos(np.pi * np.clip(fractions, 0.0, 1.0))), dtype=np.float64)
