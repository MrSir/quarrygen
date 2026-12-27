from typing import Protocol

import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON, LAYOUT_SAFETY_BERM_KEY
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.mask_distance import MaskDistance
from quarrygen.services.layout.quarry_layout import SafetyBerm
from quarrygen.services.profile.terrace_profile import EdgeDepths
from quarrygen.services.roads.road_carver import GridWindows


class EdgeDepthSource(Protocol):
    def edge_depths(self, points: FloatArray) -> EdgeDepths: ...


class BermGaps:
    def __init__(self, taper: float, distance: MaskDistance) -> None:
        self._taper = taper
        self._distance = distance

    def factor(self, road_mask: BoolArray) -> FloatArray:
        return np.asarray(1.0 - cosine_falloff(self._distance.evaluate(road_mask, self._taper) / self._taper))


class SafetyBermFeature:
    def __init__(
        self,
        berm: SafetyBerm,
        edges: EdgeDepthSource,
        outline: FloatArray,
        reach: float,
        gaps: FloatArray,
        windows: GridWindows,
    ) -> None:
        self._berm = berm
        self._edges = edges
        self._outline = outline
        self._reach = reach
        self._gaps = gaps
        self._windows = windows

    def apply(self, heights: FloatArray) -> FeatureResult:
        window = self._windows.around(self._outline, self._reach)
        depths = self._edges.edge_depths(window.points)
        bump = self.cross_section(depths) * self._gaps[window.rows, window.columns]
        painted = (bump > GEOMETRY_EPSILON) & self.on_flat_side(depths)
        return FeatureResult(
            replace_window(heights, window, heights[window.rows, window.columns] + bump),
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
