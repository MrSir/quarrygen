from dataclasses import dataclass
from typing import Protocol

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.roads.road_carver import GridWindow
from quarrygen.services.roads.road_footprint import SurfaceArea


@dataclass(frozen=True, eq=False)
class FeatureResult:
    heights: FloatArray
    areas: tuple[SurfaceArea, ...]
    garden_level: float | None = None


class Feature(Protocol):
    def apply(self, heights: FloatArray) -> FeatureResult: ...


def window_area(name: str, surface: str, shape: tuple[int, ...], window: GridWindow, local: BoolArray) -> SurfaceArea:
    mask = np.zeros(shape, dtype=np.bool_)
    mask[window.rows, window.columns] = local
    return SurfaceArea(name, surface, mask)


def replace_window(heights: FloatArray, window: GridWindow, local: FloatArray) -> FloatArray:
    replaced = np.array(heights, dtype=np.float64)
    replaced[window.rows, window.columns] = local
    return replaced
