import numpy as np

from quarrygen.services.geometry.arrays import FloatArray, IndexArray


def tile_members(tile_keys: FloatArray) -> list[IndexArray]:
    _, inverse, counts = np.unique(tile_keys, axis=0, return_inverse=True, return_counts=True)
    order = np.argsort(inverse.reshape(-1), kind="stable")
    return np.split(order, np.cumsum(counts)[:-1])
