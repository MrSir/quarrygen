import numpy as np

from quarrygen.services.geometry.arrays import FloatArray


class BruteForceSignedDistance:
    def __init__(self, polyline: FloatArray) -> None:
        vertices = np.asarray(polyline, dtype=np.float64)
        self._starts = vertices[:-1]
        self._ends = vertices[1:]

    def evaluate(self, points: FloatArray) -> FloatArray:
        flat = np.asarray(points, dtype=np.float64).reshape(-1, 2)
        signed = np.array([self._signed(point) for point in flat])
        return signed.reshape(np.asarray(points).shape[:-1])

    def _signed(self, point: FloatArray) -> float:
        if self._inside(point):
            return -self._distance(point)
        return self._distance(point)

    def _distance(self, point: FloatArray) -> float:
        edges = self._ends - self._starts
        along = np.clip(np.sum((point - self._starts) * edges, axis=1) / np.sum(edges * edges, axis=1), 0.0, 1.0)
        nearest = self._starts + along[:, np.newaxis] * edges
        return float(np.min(np.hypot(*(point - nearest).T)))

    def _inside(self, point: FloatArray) -> bool:
        crossings = 0
        for start, end in zip(self._starts, self._ends, strict=True):
            if (start[1] > point[1]) == (end[1] > point[1]):
                continue
            crossing_x = start[0] + (point[1] - start[1]) * (end[0] - start[0]) / (end[1] - start[1])
            crossings += int(point[0] < crossing_x)
        return crossings % 2 == 1
