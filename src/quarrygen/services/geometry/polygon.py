import numpy as np

from quarrygen.services.geometry.arrays import FloatArray


def polygon_centroid(polyline: FloatArray) -> FloatArray:
    starts = polyline[:-1]
    ends = polyline[1:]
    cross = starts[:, 0] * ends[:, 1] - ends[:, 0] * starts[:, 1]
    return np.asarray(((starts + ends) * cross[:, np.newaxis]).sum(axis=0) / (3.0 * cross.sum()), dtype=np.float64)


def polar_angles(points: FloatArray, centre: FloatArray) -> FloatArray:
    offsets = np.asarray(points, dtype=np.float64) - centre
    return np.asarray(np.arctan2(offsets[..., 1], offsets[..., 0]), dtype=np.float64)
