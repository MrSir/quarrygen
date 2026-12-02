import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON, LAYOUT_OUTER_BERM_KEY
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import MapSize, OuterBerm
from quarrygen.services.roads.road_footprint import SurfaceArea


class OuterBermFeature:
    def __init__(self, berm: OuterBerm, map_size: MapSize, points: FloatArray, gaps: FloatArray) -> None:
        self._berm = berm
        self._map_size = map_size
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
        return np.asarray(
            np.minimum(np.minimum(x, self._map_size.width - x), np.minimum(y, self._map_size.depth - y)),
            dtype=np.float64,
        )

    def rise(self, climbs: FloatArray) -> FloatArray:
        curve = self._berm.curve_length
        curved = self._berm.slope * np.minimum(climbs, curve) ** 2 / (2.0 * curve)
        return np.asarray(curved + self._berm.slope * np.maximum(climbs - curve, 0.0), dtype=np.float64)
