import math
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.polyline import MovingAverage, cumulative_lengths
from quarrygen.services.geometry.polyline_distance import PolylineDistance


class HeightSource(Protocol):
    def evaluate(self, points: FloatArray) -> FloatArray: ...


class HeightRule(Protocol):
    def heights(self, centreline: FloatArray) -> FloatArray: ...


class FollowTerrain:
    def __init__(self, terrain: HeightSource, smoothing_length: float, closed: bool) -> None:
        self._terrain = terrain
        self._smoothing_length = smoothing_length
        self._closed = closed

    def heights(self, centreline: FloatArray) -> FloatArray:
        lengths = cumulative_lengths(centreline)
        spacing = lengths[-1] / max(1, len(centreline) - 1)
        smoother = MovingAverage(math.ceil(self._smoothing_length / spacing))
        terrain = self._terrain.evaluate(centreline)
        return smoother.closed(terrain) if self._closed else smoother.open(terrain)


class FixedGrade:
    def __init__(self, start_height: float, end_height: float) -> None:
        self._start_height = start_height
        self._end_height = end_height

    def heights(self, centreline: FloatArray) -> FloatArray:
        lengths = cumulative_lengths(centreline)
        return np.asarray(
            self._start_height + (self._end_height - self._start_height) * lengths / lengths[-1], dtype=np.float64
        )


class SetHeights:
    def __init__(self, heights: FloatArray) -> None:
        self._heights = heights

    def heights(self, centreline: FloatArray) -> FloatArray:
        if len(centreline) != len(self._heights):
            raise ValueError(f"{len(self._heights)} heights for {len(centreline)} points")
        return self._heights


@dataclass(frozen=True, eq=False)
class Road:
    name: str
    surface: str
    centreline: FloatArray
    width: float
    height_rule: HeightRule
    fill_slope: float | None = None

    def heights(self) -> FloatArray:
        return self.height_rule.heights(self.centreline)

    def is_closed(self) -> bool:
        return bool(np.allclose(self.centreline[0], self.centreline[-1]))

    def between_ends(self, points: FloatArray) -> BoolArray:
        if self.is_closed():
            return np.ones(points.shape[:-1], dtype=np.bool_)
        start_direction = self._unit(self.centreline[1] - self.centreline[0])
        end_direction = self._unit(self.centreline[-1] - self.centreline[-2])
        after_start = (points - self.centreline[0]) @ start_direction >= -self.width / 2.0
        before_end = (points - self.centreline[-1]) @ end_direction <= self.width / 2.0
        return np.asarray(after_start & before_end)

    def stations(self) -> FloatArray:
        return cumulative_lengths(self.centreline)

    def length(self) -> float:
        return float(self.stations()[-1])

    def nearest_station(self, point: FloatArray) -> float:
        projection = PolylineDistance(self.centreline).project(np.asarray(point)[np.newaxis, :], math.inf)
        return float(projection.stations[0])

    def point_at(self, station: float) -> FloatArray:
        stations = self.stations()
        return np.array([np.interp(station, stations, self.centreline[:, axis]) for axis in range(2)])

    def height_at(self, station: float) -> float:
        return float(np.interp(station, self.stations(), self.heights()))

    @staticmethod
    def _unit(vector: FloatArray) -> FloatArray:
        return np.asarray(vector / np.linalg.norm(vector), dtype=np.float64)
