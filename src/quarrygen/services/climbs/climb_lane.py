import math
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import LANDSCAPE_MAX_FACE_SLOPE
from quarrygen.services.climbs.lane_section import LaneSection
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.relief import relief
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


@dataclass(frozen=True, eq=False)
class LaneProfile:
    heights: FloatArray
    weights: FloatArray
    slope_distances: FloatArray
    on_curve: BoolArray


@dataclass(frozen=True, eq=False)
class ClimbLaneGeometry:
    lane: ClimbLane
    line: LaneLine
    sections: tuple[LaneSection, ...]

    def first_station(self) -> float:
        return min(section.run_out_start for section in self.sections)

    def last_station(self) -> float:
        return max(section.foot_end() for section in self.sections)

    def start_station(self) -> float:
        return self.last_station() + self.lane.run_in

    def top_station(self) -> float:
        return min(section.crest_start() for section in self.sections)

    def centreline(self, margin: float) -> FloatArray:
        return self.line.points(np.array([self.first_station() - margin, self.start_station() + margin]))

    def profile(self, points: FloatArray) -> LaneProfile:
        stations = self.line.stations(points)
        heights = np.stack([section.heights(stations) for section in self.sections])
        along = np.stack([section.along_weights(stations, self.lane.blend) for section in self.sections])
        slopes = np.stack([section.slope_distances(stations) for section in self.sections])
        curves = np.stack([section.on_curve(stations) for section in self.sections])
        nearest = np.argmax(along, axis=0)[np.newaxis, ...]
        return LaneProfile(
            np.take_along_axis(heights, nearest, axis=0)[0],
            np.take_along_axis(along, nearest, axis=0)[0] * self.lateral_weights(points),
            np.take_along_axis(slopes, nearest, axis=0)[0],
            np.take_along_axis(curves, nearest, axis=0)[0],
        )

    def bank_heights(self, points: FloatArray, bank_slope: float) -> FloatArray:
        stations = self.line.stations(points)
        lateral = np.maximum(self.line.laterals(points) - self.lane.width / 2.0, 0.0)
        banks = [
            section.heights(stations)
            - section.spreads(stations, lateral, bank_slope, bank_slope, max(bank_slope, LANDSCAPE_MAX_FACE_SLOPE))
            for section in self.sections
        ]
        return np.asarray(np.max(np.stack(banks), axis=0), dtype=np.float64)

    def bank_reach(self, heights: FloatArray) -> float:
        if self.lane.bank_slope is None:
            return 0.0
        return relief(heights, *(section.levels() for section in self.sections)) / self.lane.bank_slope

    def lateral_weights(self, points: FloatArray) -> FloatArray:
        return cosine_falloff((self.line.laterals(points) - self.lane.width / 2.0) / self.lane.blend)

    def footprint(self, points: FloatArray, margin: float) -> BoolArray:
        stations = self.line.stations(points)
        along = np.stack([section.outside(stations) <= margin for section in self.sections]).any(axis=0)
        return np.asarray(along & (self.line.laterals(points) <= self.lane.width / 2.0 + margin), dtype=np.bool_)
