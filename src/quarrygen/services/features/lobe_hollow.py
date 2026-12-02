import numpy as np

from quarrygen.constants import LAYOUT_LOBE_HOLLOW_KEY, LOBE_MUD_AREA_SUFFIX, LOBE_WATER_AREA_SUFFIX
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.layout.quarry_layout import LobeHollow
from quarrygen.services.roads.road_carver import GridWindows


class LobeHollowFeature:
    def __init__(self, hollow: LobeHollow, windows: GridWindows) -> None:
        self._hollow = hollow
        self._windows = windows

    def apply(self, heights: FloatArray) -> FeatureResult:
        hollow = self._hollow
        centre = np.array([hollow.centre])
        window = self._windows.around(centre, max(hollow.radius, hollow.water_radius + hollow.mud_width))
        radii = np.linalg.norm(window.points - centre[0], axis=-1)
        lowered = heights[window.rows, window.columns] - self.dip(radii)
        mud = (radii > hollow.water_radius) & (radii <= hollow.water_radius + hollow.mud_width)
        return FeatureResult(
            replace_window(heights, window, lowered),
            (
                window_area(
                    LAYOUT_LOBE_HOLLOW_KEY + LOBE_WATER_AREA_SUFFIX,
                    hollow.water_surface,
                    heights.shape,
                    window,
                    radii <= hollow.water_radius,
                ),
                window_area(
                    LAYOUT_LOBE_HOLLOW_KEY + LOBE_MUD_AREA_SUFFIX, hollow.mud_surface, heights.shape, window, mud
                ),
            ),
        )

    def dip(self, radii: FloatArray) -> FloatArray:
        return np.asarray(self._hollow.depth * cosine_falloff(radii / self._hollow.radius))
