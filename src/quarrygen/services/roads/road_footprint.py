from dataclasses import dataclass

import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import BoolArray
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.roads.road import Road
from quarrygen.services.roads.road_carver import GridWindows


@dataclass(frozen=True, eq=False)
class SurfaceArea:
    name: str
    surface: str
    mask: BoolArray


class RoadFootprint:
    def __init__(self, shape: tuple[int, ...], spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._windows = GridWindows(shape, spacing)
        self._shape = shape

    def area(self, road: Road) -> SurfaceArea:
        half_width = road.width / 2.0
        window = self._windows.around(road.centreline, half_width)
        mask = np.zeros(self._shape, dtype=np.bool_)
        distances = PolylineDistance(road.centreline).project(window.points, half_width).distances
        mask[window.rows, window.columns] = (distances <= half_width) & road.between_ends(window.points)
        return SurfaceArea(road.name, road.surface, mask)
