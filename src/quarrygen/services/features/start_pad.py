import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING, LAYOUT_START_PAD_KEY
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import StartPad
from quarrygen.services.roads.road_carver import GridWindows


class StartPadFeature:
    def __init__(self, pad: StartPad, windows: GridWindows, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._pad = pad
        self._windows = windows
        self._spacing = spacing

    def apply(self, heights: FloatArray) -> FeatureResult:
        centre = np.array([self._pad.centre])
        window = self._windows.around(centre, self._pad.radius + self._pad.blend)
        radii = np.linalg.norm(window.points - centre[0], axis=-1)
        terrain = heights[window.rows, window.columns]
        level = GridSampler(heights, self._spacing).sample(centre)[0]
        return FeatureResult(
            replace_window(heights, window, terrain + (level - terrain) * self.weights(radii)),
            (window_area(LAYOUT_START_PAD_KEY, self._pad.surface, heights.shape, window, radii <= self._pad.radius),),
        )

    def weights(self, radii: FloatArray) -> FloatArray:
        return cosine_falloff((radii - self._pad.radius) / self._pad.blend)
