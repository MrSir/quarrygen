import math

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler


class RayFace:
    def __init__(
        self,
        heights: GridSampler,
        coordinates: GridSampler,
        centre: FloatArray,
        step: float,
        baseline: float,
    ) -> None:
        self._heights = heights
        self._coordinates = coordinates
        self._centre = centre
        self._step = step
        self._baseline = baseline

    def steepest(self, angle_degrees: float, length: float, span: tuple[float, float]) -> float:
        points = self._ray(angle_degrees, length)
        heights = self._heights.sample(points)
        coordinates = self._coordinates.sample(points)
        offset = round(self._baseline / self._step)
        lowest = np.minimum(coordinates[offset:], coordinates[:-offset])
        highest = np.maximum(coordinates[offset:], coordinates[:-offset])
        inside = (lowest >= span[0]) & (highest <= span[1])
        return float(np.max(np.abs(heights[offset:] - heights[:-offset])[inside]) / self._baseline)

    def _ray(self, angle_degrees: float, length: float) -> FloatArray:
        direction = np.array([math.cos(math.radians(angle_degrees)), math.sin(math.radians(angle_degrees))])
        distances = np.arange(0.0, length, self._step)
        return np.asarray(self._centre + distances[:, np.newaxis] * direction, dtype=np.float64)


class SlopeRun:
    def __init__(self, heights: GridSampler, step: float) -> None:
        self._heights = heights
        self._step = step

    def longest(self, start: FloatArray, angle_degrees: float, length: float, slope: float, tolerance: float) -> float:
        direction = np.array([math.cos(math.radians(angle_degrees)), math.sin(math.radians(angle_degrees))])
        points = start + np.arange(0.0, length, self._step)[:, np.newaxis] * direction
        slopes = -np.diff(self._heights.sample(points)) / self._step
        return self._longest_true(np.abs(slopes - slope) <= tolerance) * self._step

    @staticmethod
    def _longest_true(matches: BoolArray) -> int:
        best = 0
        run = 0
        for match in matches:
            run = run + 1 if match else 0
            best = max(best, run)
        return best


class MapEdgeProfiles:
    def __init__(self, heights: FloatArray, share: float) -> None:
        self._heights = heights
        self._share = share

    def inward(self, length: int) -> FloatArray:
        rows, columns = self._heights.shape
        row = round((rows - 1) * self._share)
        column = round((columns - 1) * self._share)
        return np.stack([
            self._heights[:length, column],
            self._heights[::-1, column][:length],
            self._heights[row, :length],
            self._heights[row, ::-1][:length],
        ])
