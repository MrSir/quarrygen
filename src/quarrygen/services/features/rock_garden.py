import math

import numpy as np

from quarrygen.constants import (
    HEIGHT_GRID_SPACING,
    LAYOUT_FEATURES_KEY,
    LAYOUT_ROCK_GARDEN_KEY,
    LAYOUT_ROOT_NAME,
)
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.features.rock_garden_frame import RockGardenFrame
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import RockGarden
from quarrygen.services.profile.pit_height_field import PitHeightField, on_pit_floor
from quarrygen.services.roads.road_carver import GridWindows


class RockGardenFeature:
    def __init__(
        self,
        garden: RockGarden,
        terrain: PitHeightField,
        windows: GridWindows,
        spacing: float = HEIGHT_GRID_SPACING,
    ) -> None:
        self._garden = garden
        self._windows = windows
        self._spacing = spacing
        self._frame = RockGardenFrame(garden)
        if not on_pit_floor(terrain, self._cover()).all():
            raise LayoutFormatError(
                f"{LAYOUT_ROOT_NAME}.{LAYOUT_FEATURES_KEY}.{LAYOUT_ROCK_GARDEN_KEY}", "leaves the floor"
            )

    def apply(self, heights: FloatArray) -> FeatureResult:
        window = self._windows.around(self._corners(), 0.0)
        insets = self.insets(window.points)
        terrain = heights[window.rows, window.columns]
        level = float(GridSampler(heights, self._spacing).sample(np.array([self._garden.centre]))[0])
        weights = self._frame.depth_shares(insets)
        return FeatureResult(
            replace_window(heights, window, terrain + (level - self._garden.depth - terrain) * weights),
            (window_area(LAYOUT_ROCK_GARDEN_KEY, self._garden.surface, heights.shape, window, insets >= 0.0),),
            level,
        )

    def insets(self, points: FloatArray) -> FloatArray:
        return self._frame.insets(points)

    def _corners(self) -> FloatArray:
        signs = np.array([[-1.0, -1.0], [-1.0, 1.0], [1.0, -1.0], [1.0, 1.0]])
        return self._frame.to_map(signs * self._frame.half_size)

    def _cover(self) -> FloatArray:
        along, across = (
            np.linspace(-half, half, math.ceil(2.0 * half / self._spacing) + 1) for half in self._frame.half_size
        )
        return self._frame.to_map(np.stack(np.meshgrid(along, across), axis=-1).reshape(-1, 2))
