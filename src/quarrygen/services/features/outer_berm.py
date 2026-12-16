import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON, LAYOUT_OUTER_BERM_KEY
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import OuterBerm, PlayableBounds
from quarrygen.services.roads.road_footprint import SurfaceArea


class OuterBermFeature:
    def __init__(self, berm: OuterBerm, bounds: PlayableBounds, points: FloatArray, gaps: FloatArray) -> None:
        self._berm = berm
        self._bounds = bounds
        self._points = points
        self._gaps = gaps

    def apply(self, heights: FloatArray) -> FeatureResult:
        rise = self.rise(np.clip(self._berm.width - self.edge_distances(), 0.0, self._berm.width)) * self._gaps
        return FeatureResult(
            np.asarray(heights + rise, dtype=np.float64),
            (SurfaceArea(LAYOUT_OUTER_BERM_KEY, self._berm.surface, rise > GEOMETRY_EPSILON),),
        )

    def edge_distances(self) -> FloatArray:
        x = self._points[..., 0]
        y = self._points[..., 1]
        bounds = self._bounds
        inside = np.minimum(
            np.minimum(x - bounds.x_min, bounds.x_max - x), np.minimum(y - bounds.y_min, bounds.y_max - y)
        )
        outside = np.hypot(
            np.maximum(np.maximum(bounds.x_min - x, x - bounds.x_max), 0.0),
            np.maximum(np.maximum(bounds.y_min - y, y - bounds.y_max), 0.0),
        )
        return np.asarray(np.where(inside >= 0.0, inside, outside), dtype=np.float64)

    def rise(self, climbs: FloatArray) -> FloatArray:
        curve = self._berm.curve_length
        curved = self._berm.slope * np.minimum(climbs, curve) ** 2 / (2.0 * curve)
        return np.asarray(curved + self._berm.slope * np.maximum(climbs - curve, 0.0), dtype=np.float64)
