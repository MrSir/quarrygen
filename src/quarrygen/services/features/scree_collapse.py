import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    GEOMETRY_EPSILON,
    HEIGHT_GRID_SPACING,
    LAYOUT_SCREE_COLLAPSE_KEY,
    NORMAL_LINE_REACH,
    OUTLINE_SAMPLE_SPACING,
)
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.features.safety_berm import EdgeDepthSource
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.polyline import cumulative_lengths, point_at, polyline_between
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.layout.quarry_layout import ScreeCollapse
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.road_carver import GridWindows
from quarrygen.services.roads.road_paths import RoadPaths


@dataclass(frozen=True, eq=False)
class EdgeSection:
    edge: FloatArray
    start: float
    end: float

    def polyline(self) -> FloatArray:
        return polyline_between(self.edge, self.start, self.end)

    def middle(self) -> FloatArray:
        return point_at(self.edge, (self.start + self.end) / 2.0)

    def lateral_excess(self, stations: FloatArray) -> FloatArray:
        return np.maximum(np.maximum(self.start - stations, stations - self.end), 0.0)

    def near(self, points: FloatArray, reach: float) -> BoolArray:
        return np.asarray(PolylineDistance(self.polyline()).project(points, reach).distances <= reach)


class FaceTopEdge:
    def __init__(
        self,
        edges: EdgeDepthSource,
        pit_centre: FloatArray,
        lines: NormalLines,
        search: NormalLineSearch,
        paths: RoadPaths,
        spacing: float = OUTLINE_SAMPLE_SPACING,
    ) -> None:
        self._edges = edges
        self._pit_centre = pit_centre
        self._lines = lines
        self._search = search
        self._paths = paths
        self._spacing = spacing

    def section(self, angle_degrees: float, face: int, length: float) -> EdgeSection:
        return self._section(angle_degrees, length, lambda points: self._edges.edge_depths(points).face(face))

    def section_behind(self, angle_degrees: float, face: int, length: float, setback: float) -> EdgeSection:
        return self._section(angle_degrees, length, lambda points: self._edges.edge_depths(points).face(face) + setback)

    def _section(self, angle_degrees: float, length: float, depths: Callable[[FloatArray], FloatArray]) -> EdgeSection:
        half_count = math.ceil(NORMAL_LINE_REACH / self._spacing)
        centre = self._lines.index_at_angle(angle_degrees, self._pit_centre)
        indices = np.mod(centre + np.arange(-half_count, half_count + 1), self._lines.count).astype(np.intp)
        offsets = self._search.solve(
            depths,
            indices,
            np.full(len(indices), -NORMAL_LINE_REACH),
            np.full(len(indices), NORMAL_LINE_REACH),
        )
        edge = self._paths.open(indices, offsets)
        middle = self._station(
            edge, self._lines.points(indices[half_count : half_count + 1], offsets[half_count : half_count + 1])
        )
        return EdgeSection(edge, middle - length / 2.0, middle + length / 2.0)

    @staticmethod
    def _station(polyline: FloatArray, point: FloatArray) -> float:
        return float(PolylineDistance(polyline).project(point, math.inf).stations[0])


class ScreeCollapseFeature:
    def __init__(
        self,
        scree: ScreeCollapse,
        section: EdgeSection,
        edges: EdgeDepthSource,
        bottom_height: float,
        windows: GridWindows,
        spacing: float = HEIGHT_GRID_SPACING,
    ) -> None:
        self._scree = scree
        self._section = section
        self._edges = edges
        self._bottom_height = bottom_height
        self._windows = windows
        self._spacing = spacing

    def apply(self, heights: FloatArray) -> FeatureResult:
        top_heights = GridSampler(heights, self._spacing).sample(self._section.edge)
        run = (float(np.max(top_heights)) - self._bottom_height) / self._scree.slope
        window = self._windows.around(
            self._section.polyline(), run * (1.0 + self._scree.fan_spread) + self._scree.blend
        )
        terrain = heights[window.rows, window.columns]
        depths = self._edges.edge_depths(window.points).face(self._scree.face)
        stations = PolylineDistance(self._section.edge).project(window.points, math.inf).stations
        surface = self.surface(np.interp(stations, cumulative_lengths(self._section.edge), top_heights), depths)
        weights = self.weights(stations, depths)
        return FeatureResult(
            replace_window(heights, window, terrain + (surface - terrain) * weights),
            (
                window_area(
                    LAYOUT_SCREE_COLLAPSE_KEY,
                    self._scree.surface,
                    heights.shape,
                    window,
                    (weights > 0.5) & (surface > self._bottom_height + GEOMETRY_EPSILON),
                ),
            ),
        )

    def surface(self, top_heights: FloatArray, depths: FloatArray) -> FloatArray:
        talus = top_heights - self._scree.slope * np.maximum(depths, 0.0)
        return np.asarray(np.maximum(talus, self._bottom_height), dtype=np.float64)

    def weights(self, stations: FloatArray, depths: FloatArray) -> FloatArray:
        widths = self._scree.blend + self._scree.fan_spread * np.maximum(depths, 0.0)
        fan = cosine_falloff(self._section.lateral_excess(stations) / widths)
        return np.asarray(np.where(depths > 0.0, fan, 0.0), dtype=np.float64)
