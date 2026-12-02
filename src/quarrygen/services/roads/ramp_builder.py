import math
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    NORMAL_LINE_REACH,
    RAMP_PATH_ITERATIONS,
    ROAD_LINK_FOOT_SUFFIX,
    ROAD_LINK_TOP_SUFFIX,
    ROAD_PATH_SMOOTHING_LENGTH,
    TERRACE_FACE_COORDINATES,
)
from quarrygen.services.geometry.arrays import FloatArray, IndexArray
from quarrygen.services.geometry.polyline import cumulative_lengths, truncate_polyline
from quarrygen.services.layout.quarry_layout import Ramp
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.ring_roads import RingRoad
from quarrygen.services.roads.road import FixedGrade, Road
from quarrygen.services.roads.road_paths import RoadPaths


@dataclass(frozen=True)
class RampSpec:
    name: str
    ramp: Ramp
    face: int
    surface: str
    link_surface: str
    link_length: float


@dataclass(frozen=True, eq=False)
class RampPath:
    indices: IndexArray
    offsets: FloatArray
    start_height: float
    end_height: float
    end_station: int


@dataclass(frozen=True, eq=False)
class RampRoads:
    top_link: Road
    ramp: Road
    foot_link: Road | None


class RampBuilder:
    def __init__(
        self,
        terrain: PitHeightField,
        lines: NormalLines,
        search: NormalLineSearch,
        paths: RoadPaths,
    ) -> None:
        self._terrain = terrain
        self._lines = lines
        self._search = search
        self._paths = paths

    def build(self, spec: RampSpec, top_road: RingRoad, foot_road: RingRoad | None = None) -> RampRoads:
        path = self._path(spec)
        centreline = self._paths.open(path.indices, path.offsets)
        length = (path.start_height - path.end_height) / spec.ramp.grade
        ramp = Road(
            spec.name,
            spec.surface,
            truncate_polyline(centreline, length),
            spec.ramp.width,
            FixedGrade(path.start_height, path.end_height),
        )
        return RampRoads(
            self._top_link(spec, path, ramp, top_road),
            ramp,
            None if foot_road is None else self._foot_link(spec, path, ramp, foot_road),
        )

    def _path(self, spec: RampSpec) -> RampPath:
        start = self._lines.index_at_angle(spec.ramp.start_angle_degrees, self._terrain.pit_centre)
        indices = self._lines.walk(start, self._lines.count // 2, spec.ramp.clockwise)
        top, toe = (self._face_line(indices, coordinate) for coordinate in TERRACE_FACE_COORDINATES[spec.face])
        start_height = self._height(indices, top)
        end_height = self._height(indices, toe)
        offsets = (top + toe) / 2.0 - spec.ramp.face_offset
        for _ in range(RAMP_PATH_ITERATIONS):
            targets = np.maximum(start_height - spec.ramp.grade * self._along(indices, offsets), end_height)
            offsets = self._contour(indices, targets, top, toe) - spec.ramp.face_offset
        end = self._end_station(spec, indices, offsets, (start_height - end_height) / spec.ramp.grade)
        kept = end + 1 + math.ceil(ROAD_PATH_SMOOTHING_LENGTH / self._paths.spacing)
        return RampPath(indices[:kept], offsets[:kept], start_height, end_height, end)

    def _height(self, indices: IndexArray, offsets: FloatArray) -> float:
        return float(self._terrain.evaluate(self._lines.points(indices[:1], offsets[:1]))[0])

    def _along(self, indices: IndexArray, offsets: FloatArray) -> FloatArray:
        return cumulative_lengths(self._lines.points(indices, offsets))

    def _end_station(self, spec: RampSpec, indices: IndexArray, offsets: FloatArray, length: float) -> int:
        along = self._along(indices, offsets)
        if along[-1] < length:
            raise ValueError(f"{spec.name}: needs {length:.1f} m of wall, the outline gives {along[-1]:.1f} m")
        return int(np.searchsorted(along, length)) + 1

    def _face_line(self, indices: IndexArray, coordinate: float) -> FloatArray:
        return self._search.solve(
            lambda points: self._terrain.terrace_coordinate(points) - coordinate,
            indices,
            np.full(len(indices), -NORMAL_LINE_REACH),
            np.full(len(indices), NORMAL_LINE_REACH),
        )

    def _contour(self, indices: IndexArray, targets: FloatArray, top: FloatArray, toe: FloatArray) -> FloatArray:
        return self._search.solve(lambda points: targets - self._terrain.evaluate(points), indices, top, toe)

    def _top_link(self, spec: RampSpec, path: RampPath, ramp: Road, top_road: RingRoad) -> Road:
        count = self._link_count(spec)
        indices = self._lines.walk(int(path.indices[0]), count + 1, not spec.ramp.clockwise)[::-1]
        offsets = self._blend(top_road.offsets[indices], np.full(count + 1, path.offsets[0]))
        centreline = self._paths.polyline(
            np.vstack([self._lines.points(indices, offsets)[:-1], ramp.centreline[:1]]),
        )
        return Road(
            spec.name + ROAD_LINK_TOP_SUFFIX,
            spec.link_surface,
            centreline,
            spec.ramp.width,
            FixedGrade(top_road.road.height_at(top_road.road.nearest_station(centreline[0])), float(ramp.heights()[0])),
        )

    def _foot_link(self, spec: RampSpec, path: RampPath, ramp: Road, foot_road: RingRoad) -> Road:
        count = self._link_count(spec)
        first = int(path.indices[path.end_station])
        indices = self._lines.walk(first, count + 1, spec.ramp.clockwise)
        offsets = self._blend(np.full(count + 1, path.offsets[path.end_station]), foot_road.offsets[indices])
        centreline = self._paths.polyline(
            np.vstack([ramp.centreline[-1:], self._lines.points(indices, offsets)[1:]]),
        )
        return Road(
            spec.name + ROAD_LINK_FOOT_SUFFIX,
            spec.link_surface,
            centreline,
            spec.ramp.width,
            FixedGrade(
                float(ramp.heights()[-1]), foot_road.road.height_at(foot_road.road.nearest_station(centreline[-1]))
            ),
        )

    def _link_count(self, spec: RampSpec) -> int:
        return max(1, math.ceil(spec.link_length / self._paths.spacing))

    @staticmethod
    def _blend(starts: FloatArray, ends: FloatArray) -> FloatArray:
        fraction = np.linspace(0.0, 1.0, len(starts))
        weight = fraction * fraction * (3.0 - 2.0 * fraction)
        return np.asarray(starts + (ends - starts) * weight, dtype=np.float64)
