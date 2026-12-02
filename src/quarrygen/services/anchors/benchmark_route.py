import math
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    ANCHOR_NAME_SEPARATOR,
    ANCHOR_ROUTE_INDEX_DIGITS,
    GEOMETRY_EPSILON,
    LAYOUT_ANCHORS_KEY,
    LAYOUT_BENCHMARK_ROUTE_KEY,
    LAYOUT_LEGS_KEY,
    LAYOUT_ROOT_NAME,
)
from quarrygen.services.anchors.anchor import Anchor, AnchorPlacer
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline import cumulative_lengths, points_at
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import AnchorLeg, BenchmarkRoute, PathLeg


@dataclass(frozen=True, eq=False)
class RoutePath:
    points: FloatArray
    closed: bool

    def length(self) -> float:
        return float(cumulative_lengths(self.points)[-1])

    def nearest_station(self, point: FloatArray) -> float:
        return float(PolylineDistance(self.points).project(point[np.newaxis, :], math.inf).stations[0])

    def counterclockwise(self) -> bool:
        following = np.roll(self.points, -1, axis=0)
        return float(np.sum(self.points[:, 0] * following[:, 1] - following[:, 0] * self.points[:, 1])) > 0.0

    def end_station(self, start: float, leg: PathLeg) -> float:
        if leg.to is not None:
            return self._unwrapped(start, self.nearest_station(np.array(leg.to)), self.forward(leg))
        if self.closed:
            return start + (self.length() if self.forward(leg) else -self.length())
        return self.length() if start <= self.length() / 2.0 else 0.0

    def forward(self, leg: PathLeg) -> bool:
        if leg.clockwise is None or not self.closed:
            return True
        return leg.clockwise != self.counterclockwise()

    def walk(self, start: float, end: float, spacing: float) -> FloatArray:
        stations = np.linspace(start, end, max(1, math.ceil(abs(end - start) / spacing)) + 1)
        if self.closed:
            stations = np.mod(stations, self.length())
        return points_at(self.points, stations)

    def _unwrapped(self, start: float, end: float, forward: bool) -> float:
        if not self.closed:
            return end
        if forward and end < start:
            return end + self.length()
        if not forward and end > start:
            return end - self.length()
        return end


class BenchmarkRouteBuilder:
    def __init__(self, paths: dict[str, RoutePath], anchors: tuple[Anchor, ...], placer: AnchorPlacer) -> None:
        self._paths = paths
        self._anchors = {anchor.name: anchor for anchor in anchors}
        self._placer = placer

    def build(self, route: BenchmarkRoute) -> tuple[Anchor, ...]:
        points = np.zeros((0, 2))
        for index, leg in enumerate(route.legs):
            points = np.vstack([points, self.leg(index, leg, points, route.spacing)])
        waypoints = self.distinct(points)
        names = tuple(
            f"{LAYOUT_BENCHMARK_ROUTE_KEY}{ANCHOR_NAME_SEPARATOR}{index:0{ANCHOR_ROUTE_INDEX_DIGITS}d}"
            for index in range(len(waypoints))
        )
        return self._placer.chain(names, waypoints)

    def leg(self, index: int, leg: PathLeg | AnchorLeg, points: FloatArray, spacing: float) -> FloatArray:
        if isinstance(leg, AnchorLeg):
            return np.array([self.anchor_position(index, name) for name in leg.anchors], dtype=np.float64)
        path = self.path(index, leg)
        start = path.nearest_station(points[-1]) if len(points) else 0.0
        return path.walk(start, path.end_station(start, leg), spacing)

    def path(self, index: int, leg: PathLeg) -> RoutePath:
        if leg.path not in self._paths:
            raise LayoutFormatError(self._leg_path(index), f"names no path: {leg.path!r}, known {sorted(self._paths)}")
        return self._paths[leg.path]

    def anchor_position(self, index: int, name: str) -> tuple[float, float]:
        if name not in self._anchors:
            raise LayoutFormatError(self._leg_path(index), f"names no anchor: {name!r}")
        return self._anchors[name].x, self._anchors[name].y

    @staticmethod
    def distinct(points: FloatArray) -> FloatArray:
        steps = np.linalg.norm(np.diff(points, axis=0), axis=1)
        return np.asarray(points[np.concatenate(([True], steps > GEOMETRY_EPSILON))], dtype=np.float64)

    @staticmethod
    def _leg_path(index: int) -> str:
        return f"{LAYOUT_ROOT_NAME}.{LAYOUT_ANCHORS_KEY}.{LAYOUT_BENCHMARK_ROUTE_KEY}.{LAYOUT_LEGS_KEY}[{index}]"
