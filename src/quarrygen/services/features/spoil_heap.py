import math

import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.polygon import polar_angles
from quarrygen.services.layout.quarry_layout import SpoilHeap
from quarrygen.services.profile.rounded_ramp import RoundedRamp
from quarrygen.services.roads.road_carver import GridWindows


class SpoilHeapFeature:
    def __init__(self, heap: SpoilHeap, surface: str, ramp: RoundedRamp, windows: GridWindows) -> None:
        self._heap = heap
        self._surface = surface
        self._ramp = ramp
        self._windows = windows

    def apply(self, heights: FloatArray) -> FeatureResult:
        centre = np.array([self._heap.centre])
        window = self._windows.around(centre, self.reach())
        mound = self.mound(window.points)
        return FeatureResult(
            replace_window(heights, window, heights[window.rows, window.columns] + mound),
            (window_area(self._heap.name, self._surface, heights.shape, window, mound > GEOMETRY_EPSILON),),
        )

    def reach(self) -> float:
        slopes = [self._heap.slope] if self._heap.long_side is None else [self._heap.slope, self._heap.long_side.slope]
        return self._heap.top_radius + self._heap.height / min(slopes) + self._ramp.rounding

    def mound(self, points: FloatArray) -> FloatArray:
        centre = np.array(self._heap.centre)
        radii = np.linalg.norm(points - centre, axis=-1)
        starts = np.full_like(radii, self._heap.top_radius)
        fractions = self._ramp.evaluate(radii, starts, starts + self.runs(polar_angles(points, centre)))
        return np.asarray(self._heap.height * (1.0 - fractions), dtype=np.float64)

    def runs(self, angles: FloatArray) -> FloatArray:
        base = np.full_like(angles, self._heap.height / self._heap.slope)
        side = self._heap.long_side
        if side is None:
            return base
        offsets = np.abs(np.mod(angles - math.radians(side.angle_degrees) + math.pi, 2.0 * math.pi) - math.pi)
        weights = cosine_falloff(offsets / math.radians(side.spread_degrees))
        return np.asarray(base + (self._heap.height / side.slope - base) * weights, dtype=np.float64)
