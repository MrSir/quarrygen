from typing import Protocol

import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON, LAYOUT_SAFETY_BERM_KEY
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.mask_distance import MaskDistance, SmoothMaskDistance
from quarrygen.services.layout.quarry_layout import SafetyBerm
from quarrygen.services.profile.terrace_profile import EdgeDepths
from quarrygen.services.roads.road_carver import GridWindow, GridWindows


class EdgeDepthSource(Protocol):
    def outline_distances(self, points: FloatArray) -> FloatArray: ...

    def edge_depths(self, points: FloatArray, outline_distances: FloatArray | None = None) -> EdgeDepths: ...

    def evaluate(self, points: FloatArray, outline_distances: FloatArray | None = None) -> FloatArray: ...


class BermGaps:
    def __init__(self, taper: float, distance: MaskDistance) -> None:
        self._taper = taper
        self._distance = distance

    def factor(self, road_mask: BoolArray) -> FloatArray:
        return np.asarray(1.0 - cosine_falloff(self._distance.evaluate(road_mask, self._taper) / self._taper))


class RampGaps:
    def __init__(self, ramps: BoolArray, taper: float, level_tolerance: float, distance: SmoothMaskDistance) -> None:
        self._ramps = ramps
        self._taper = taper
        self._level_tolerance = level_tolerance
        self._distance = distance

    def factor(self, window: GridWindow, level_ground: BoolArray, cut: FloatArray) -> FloatArray:
        crossing = self._ramps[window.rows, window.columns] & level_ground & (np.abs(cut) <= self._level_tolerance)
        return np.asarray(1.0 - cosine_falloff(self._distance.evaluate(crossing, self._taper) / self._taper))


class SafetyBermFeature:
    def __init__(
        self,
        berm: SafetyBerm,
        edges: EdgeDepthSource,
        outline: FloatArray,
        reach: float,
        gaps: FloatArray,
        ramp_gaps: RampGaps,
        windows: GridWindows,
    ) -> None:
        self._berm = berm
        self._edges = edges
        self._outline = outline
        self._reach = reach
        self._gaps = gaps
        self._ramp_gaps = ramp_gaps
        self._windows = windows

    def apply(self, heights: FloatArray) -> FeatureResult:
        window = self._windows.around(self._outline, self._reach)
        distances = self._edges.outline_distances(window.points)
        depths = self._edges.edge_depths(window.points, distances)
        terrain = heights[window.rows, window.columns]
        flat_side = self.on_flat_side(depths)
        ramp_factor = self._ramp_gaps.factor(
            window, flat_side, terrain - self._edges.evaluate(window.points, distances)
        )
        bump = self.cross_section(depths) * np.minimum(self._gaps[window.rows, window.columns], ramp_factor)
        painted = (bump > GEOMETRY_EPSILON) & flat_side
        return FeatureResult(
            replace_window(heights, window, terrain + bump),
            (window_area(LAYOUT_SAFETY_BERM_KEY, self._berm.surface, heights.shape, window, painted),),
        )

    def cross_section(self, depths: EdgeDepths) -> FloatArray:
        return np.maximum(
            self.bump(depths.upper - self._berm.rim_offset), self.bump(depths.lower - self._berm.lip_offset)
        )

    def on_flat_side(self, depths: EdgeDepths) -> BoolArray:
        return np.asarray(
            self.covers(depths.upper, self._berm.rim_offset) | self.covers(depths.lower, self._berm.lip_offset),
            dtype=np.bool_,
        )

    def covers(self, depths: FloatArray, offset: float) -> BoolArray:
        return np.asarray((depths <= 0.0) & (self.bump(depths - offset) > GEOMETRY_EPSILON), dtype=np.bool_)

    def bump(self, offsets: FloatArray) -> FloatArray:
        return np.asarray(self._berm.height * cosine_falloff(np.abs(offsets) / (self._berm.width / 2.0)))
