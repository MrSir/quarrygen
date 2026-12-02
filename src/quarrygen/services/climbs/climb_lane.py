import math
from dataclasses import dataclass

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.layout.quarry_layout import ClimbLane


@dataclass(frozen=True, eq=False)
class LaneLine:
    origin: FloatArray
    direction: FloatArray

    def points(self, stations: FloatArray) -> FloatArray:
        return np.asarray(self.origin + np.asarray(stations)[..., np.newaxis] * self.direction, dtype=np.float64)

    def stations(self, points: FloatArray) -> FloatArray:
        return np.asarray((points - self.origin) @ self.direction, dtype=np.float64)

    def laterals(self, points: FloatArray) -> FloatArray:
        offsets = points - self.origin
        return np.asarray(
            np.abs(offsets[..., 0] * self.direction[1] - offsets[..., 1] * self.direction[0]), dtype=np.float64
        )

    def uphill_yaw_degrees(self) -> float:
        return math.degrees(math.atan2(-self.direction[1], -self.direction[0]))


@dataclass(frozen=True)
class LaneSection:
    run_out_start: float
    top: float
    foot: float
    top_height: float
    bottom_height: float
    grade: float

    def heights(self, stations: FloatArray) -> FloatArray:
        return np.asarray(
            np.clip(self.bottom_height + self.grade * (self.foot - stations), self.bottom_height, self.top_height),
            dtype=np.float64,
        )

    def along_weights(self, stations: FloatArray, blend: float) -> FloatArray:
        return cosine_falloff(self.outside(stations) / blend)

    def outside(self, stations: FloatArray) -> FloatArray:
        return np.asarray(
            np.maximum(np.maximum(self.run_out_start - stations, stations - self.foot), 0.0), dtype=np.float64
        )

    def slope_distances(self, stations: FloatArray) -> FloatArray:
        return np.asarray(np.maximum(np.maximum(self.top - stations, stations - self.foot), 0.0), dtype=np.float64)


@dataclass(frozen=True, eq=False)
class LaneProfile:
    heights: FloatArray
    weights: FloatArray
    slope_distances: FloatArray


@dataclass(frozen=True, eq=False)
class ClimbLaneGeometry:
    lane: ClimbLane
    line: LaneLine
    sections: tuple[LaneSection, ...]

    def first_station(self) -> float:
        return min(section.run_out_start for section in self.sections)

    def last_station(self) -> float:
        return max(section.foot for section in self.sections)

    def start_station(self) -> float:
        return self.last_station() + self.lane.run_in

    def top_station(self) -> float:
        return min(section.top for section in self.sections)

    def centreline(self, margin: float) -> FloatArray:
        return self.line.points(np.array([self.first_station() - margin, self.start_station() + margin]))

    def profile(self, points: FloatArray) -> LaneProfile:
        stations = self.line.stations(points)
        heights = np.stack([section.heights(stations) for section in self.sections])
        along = np.stack([section.along_weights(stations, self.lane.blend) for section in self.sections])
        slopes = np.stack([section.slope_distances(stations) for section in self.sections])
        nearest = np.argmax(along, axis=0)[np.newaxis, ...]
        return LaneProfile(
            np.take_along_axis(heights, nearest, axis=0)[0],
            np.take_along_axis(along, nearest, axis=0)[0] * self.lateral_weights(points),
            np.take_along_axis(slopes, nearest, axis=0)[0],
        )

    def lateral_weights(self, points: FloatArray) -> FloatArray:
        return cosine_falloff((self.line.laterals(points) - self.lane.width / 2.0) / self.lane.blend)

    def footprint(self, points: FloatArray, margin: float) -> BoolArray:
        stations = self.line.stations(points)
        along = np.stack([section.outside(stations) <= margin for section in self.sections]).any(axis=0)
        return np.asarray(along & (self.line.laterals(points) <= self.lane.width / 2.0 + margin), dtype=np.bool_)
