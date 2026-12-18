import math
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from quarrygen.constants import UPPER_FACE_INDEX
from quarrygen.services.features.scree_collapse import FaceTopEdge
from quarrygen.services.geometry.arrays import BoolArray, FloatArray, UInt8Array
from quarrygen.services.geometry.mask_distance import MaskDistance
from quarrygen.services.geometry.polyline import point_at
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.layout.quarry_layout import Forest, Trail, Viewpoint
from quarrygen.services.roads.road import Road
from quarrygen.services.roads.road_carver import GridWindows


@dataclass(frozen=True, eq=False)
class ViewpointGeometry:
    viewpoint: Viewpoint
    rim_point: FloatArray
    trail_point: FloatArray
    fence: FloatArray

    def __post_init__(self) -> None:
        if np.allclose(self.rim_point, self.trail_point):
            raise ValueError(f"viewpoint {self.viewpoint.name}: the trail passes through its rim point")

    def spur(self) -> FloatArray:
        return np.vstack([self.rim_point, self.trail_point])


@dataclass(frozen=True, eq=False)
class ForestPaths:
    trail: FloatArray
    viewpoints: tuple[ViewpointGeometry, ...]


def nearest_point(polyline: FloatArray, point: FloatArray) -> FloatArray:
    return point_at(polyline, float(PolylineDistance(polyline).project(point[np.newaxis, :], math.inf).stations[0]))


class PolylinePaths(Protocol):
    def polyline(self, points: FloatArray) -> FloatArray: ...


class TrailBuilder:
    def __init__(self, rim_road: FloatArray, paths: PolylinePaths) -> None:
        self._rim_road = rim_road
        self._paths = paths

    def build(self, trail: Trail) -> FloatArray:
        points = np.array(trail.points, dtype=np.float64)
        return self._paths.polyline(
            np.vstack([
                nearest_point(self._rim_road, points[0]),
                points,
                nearest_point(self._rim_road, points[-1]),
            ])
        )


class ViewpointBuilder:
    def __init__(self, top_edge: FaceTopEdge) -> None:
        self._top_edge = top_edge

    def build(self, viewpoint: Viewpoint, trail: FloatArray) -> ViewpointGeometry:
        rim_point = self._top_edge.section(viewpoint.angle_degrees, UPPER_FACE_INDEX, viewpoint.fence_length).middle()
        fence = self._top_edge.section_behind(
            viewpoint.angle_degrees, UPPER_FACE_INDEX, viewpoint.fence_length, viewpoint.fence_offset
        ).polyline()
        return ViewpointGeometry(viewpoint, rim_point, nearest_point(trail, rim_point), fence)


class ForestPathBuilder:
    def __init__(self, trails: TrailBuilder, viewpoints: ViewpointBuilder) -> None:
        self._trails = trails
        self._viewpoints = viewpoints

    def build(self, forest: Forest) -> ForestPaths:
        trail = self._trails.build(forest.trail)
        return ForestPaths(trail, tuple(self._viewpoints.build(viewpoint, trail) for viewpoint in forest.viewpoints))


class ForestMask:
    def __init__(
        self,
        forest: Forest,
        rim_offset: float,
        distance: MaskDistance,
        windows: GridWindows,
        roads: tuple[Road, ...],
    ) -> None:
        self._forest = forest
        self._roads = roads
        self._rim_offset = rim_offset
        self._distance = distance
        self._windows = windows

    def evaluate(self, signed_distances: FloatArray, blocked: BoolArray, paths: ForestPaths) -> UInt8Array:
        belt = (signed_distances > self._rim_offset) & self.band(blocked.shape, paths)
        cleared = np.isfinite(self._distance.evaluate(blocked, self._forest.road_clearance))
        return np.asarray(belt & ~cleared & ~self.corridor(blocked.shape, paths), dtype=np.uint8)

    def band(self, shape: tuple[int, ...], paths: ForestPaths) -> BoolArray:
        width = self._forest.band_width
        mask = self.near(shape, paths.trail, self._forest.trail.width / 2.0 + width)
        for road in self._roads:
            mask |= self.near(shape, road.centreline, road.width / 2.0 + width)
        return mask

    def corridor(self, shape: tuple[int, ...], paths: ForestPaths) -> BoolArray:
        reach = self._forest.trail.width / 2.0 + self._forest.trail.clearance
        mask = self.near(shape, paths.trail, reach)
        for viewpoint in paths.viewpoints:
            mask |= self.near(shape, viewpoint.spur(), reach)
            mask |= self.near(shape, np.vstack([viewpoint.rim_point, viewpoint.rim_point]), viewpoint.viewpoint.radius)
        return mask

    def near(self, shape: tuple[int, ...], polyline: FloatArray, reach: float) -> BoolArray:
        window = self._windows.around(polyline, reach)
        mask = np.zeros(shape, dtype=np.bool_)
        mask[window.rows, window.columns] = PolylineDistance(polyline).project(window.points, reach).distances <= reach
        return mask
