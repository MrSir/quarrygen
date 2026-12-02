import math

import numpy as np

from quarrygen.services.geometry.arrays import FloatArray


def cumulative_lengths(points: FloatArray) -> FloatArray:
    return np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))))


def resample_polyline(points: FloatArray, spacing: float) -> FloatArray:
    lengths = cumulative_lengths(points)
    targets = np.linspace(0.0, lengths[-1], max(1, math.ceil(lengths[-1] / spacing)) + 1)
    return np.stack([np.interp(targets, lengths, points[:, axis]) for axis in range(points.shape[1])], axis=-1)


def truncate_polyline(points: FloatArray, length: float) -> FloatArray:
    lengths = cumulative_lengths(points)
    keep = int(np.searchsorted(lengths, length))
    end = np.array([np.interp(length, lengths, points[:, axis]) for axis in range(points.shape[1])])
    return np.vstack([points[:keep], end[np.newaxis, :]])


def points_at(points: FloatArray, stations: FloatArray) -> FloatArray:
    lengths = cumulative_lengths(points)
    return np.stack([np.interp(stations, lengths, points[:, axis]) for axis in range(points.shape[1])], axis=-1)


def point_at(points: FloatArray, station: float) -> FloatArray:
    return points_at(points, np.array([station]))[0]


def polyline_between(points: FloatArray, start: float, end: float) -> FloatArray:
    lengths = cumulative_lengths(points)
    inner = lengths[(lengths > start) & (lengths < end)]
    stations = np.concatenate(([start], inner, [end]))
    return np.stack([np.interp(stations, lengths, points[:, axis]) for axis in range(points.shape[1])], axis=-1)


class MovingAverage:
    def __init__(self, window: int) -> None:
        self._half = max(0, window // 2)

    def open(self, values: FloatArray) -> FloatArray:
        if self._half == 0 or len(values) < 2:
            return np.array(values, dtype=np.float64)
        half = min(self._half, len(values) - 1)
        before = 2.0 * values[:1] - values[half:0:-1]
        after = 2.0 * values[-1:] - values[-2 : -half - 2 : -1]
        return self._average(np.concatenate([before, values, after]), half)

    def closed(self, values: FloatArray) -> FloatArray:
        if self._half == 0:
            return np.array(values, dtype=np.float64)
        ring = values[:-1]
        half = min(self._half, len(ring) // 2)
        averaged = self._average(np.concatenate([ring[-half:], ring, ring[:half]]), half) if half else ring
        return np.concatenate([averaged, averaged[:1]])

    @staticmethod
    def _average(padded: FloatArray, half: int) -> FloatArray:
        window = 2 * half + 1
        sums = np.cumsum(np.concatenate([np.zeros_like(padded[:1]), padded]), axis=0)
        return np.asarray((sums[window:] - sums[:-window]) / window, dtype=np.float64)
