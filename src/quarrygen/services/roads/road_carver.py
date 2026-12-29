from dataclasses import dataclass

import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING, SHOULDER_BLEND_MAX_GRADE
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.polyline_distance import PolylineDistance, PolylineProjection
from quarrygen.services.geometry.relief import relief
from quarrygen.services.layout.quarry_layout import Shoulder
from quarrygen.services.roads.road import Road
from quarrygen.services.roads.slope_envelope import SlopeEnvelope


@dataclass(frozen=True)
class GridWindow:
    rows: slice
    columns: slice
    points: FloatArray


class GridWindows:
    def __init__(self, shape: tuple[int, ...], spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._shape = shape
        self._spacing = spacing

    def around(self, centreline: FloatArray, reach: float) -> GridWindow:
        lower = np.floor((centreline.min(axis=0) - reach) / self._spacing).astype(int)
        upper = np.ceil((centreline.max(axis=0) + reach) / self._spacing).astype(int) + 1
        columns = slice(max(0, int(lower[0])), min(self._shape[1], int(upper[0])))
        rows = slice(max(0, int(lower[1])), min(self._shape[0], int(upper[1])))
        xs = np.arange(columns.start, max(columns.start, columns.stop)) * self._spacing
        ys = np.arange(rows.start, max(rows.start, rows.stop)) * self._spacing
        return GridWindow(rows, columns, np.stack(np.meshgrid(xs, ys), axis=-1))


def near_polyline(windows: GridWindows, shape: tuple[int, ...], polyline: FloatArray, reach: float) -> BoolArray:
    window = windows.around(polyline, reach)
    mask = np.zeros(shape, dtype=np.bool_)
    mask[window.rows, window.columns] = PolylineDistance(polyline).project(window.points, reach).distances <= reach
    return mask


class RoadCarver:
    def __init__(self, crossfall: float, shoulder: Shoulder, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._crossfall = crossfall
        self._shoulder = shoulder
        self._spacing = spacing

    def carve(self, heights: FloatArray, road: Road, protected: BoolArray) -> FloatArray:
        reach = self._reach(heights, road)
        window = GridWindows(heights.shape, self._spacing).around(road.centreline, reach)
        projection = PolylineDistance(road.centreline).project(window.points, reach)
        carved = np.array(heights, dtype=np.float64)
        terrain = carved[window.rows, window.columns]
        centre_heights = np.interp(projection.stations, road.stations(), road.heights())
        edge_points = self._edge_points(window.points, projection, road)
        edge_terrain = GridSampler(heights, self._spacing).sample(edge_points)
        shaped = self._shape(terrain, edge_terrain, centre_heights, projection, road)
        reached = (projection.distances <= reach) & road.between_ends(window.points)
        on_road = reached & (projection.distances <= road.width / 2.0)
        fixed = protected[window.rows, window.columns] & ~on_road
        beside = SlopeEnvelope(self._steepest(road), self._spacing).limit(terrain, shaped, fixed)
        carved[window.rows, window.columns] = np.where(on_road, shaped, np.where(reached & ~fixed, beside, terrain))
        return carved

    def resurface(self, heights: FloatArray, road: Road) -> FloatArray:
        half_width = road.width / 2.0
        window = GridWindows(heights.shape, self._spacing).around(road.centreline, half_width)
        projection = PolylineDistance(road.centreline).project(window.points, half_width)
        on_road = (projection.distances <= half_width) & road.between_ends(window.points)
        surface = self._surface(np.interp(projection.stations, road.stations(), road.heights()), projection, road)
        resurfaced = np.array(heights, dtype=np.float64)
        resurfaced[window.rows, window.columns] = np.where(on_road, surface, resurfaced[window.rows, window.columns])
        return resurfaced

    def _surface(self, centre_heights: FloatArray, projection: PolylineProjection, road: Road) -> FloatArray:
        return np.asarray(
            centre_heights - self._crossfall * np.minimum(projection.distances, road.width / 2.0), dtype=np.float64
        )

    def _reach(self, heights: FloatArray, road: Road) -> float:
        gentlest = min(self._steepest_fill(road), self._shoulder.steepest_cut())
        return road.width / 2.0 + self._shoulder.width + relief(heights, road.heights()) / gentlest

    def _steepest(self, road: Road) -> float:
        return max(self._steepest_fill(road), self._shoulder.steepest_cut())

    def _steepest_fill(self, road: Road) -> float:
        return self._shoulder.slope if road.fill_slope is None else road.fill_slope

    @staticmethod
    def _edge_points(points: FloatArray, projection: PolylineProjection, road: Road) -> FloatArray:
        half_width = road.width / 2.0
        nearest = np.stack(
            [np.interp(projection.stations, road.stations(), road.centreline[:, axis]) for axis in range(2)],
            axis=-1,
        )
        scale = half_width / np.maximum(projection.distances, half_width)
        return np.asarray(nearest + (points - nearest) * scale[..., np.newaxis], dtype=np.float64)

    def _shape(
        self,
        terrain: FloatArray,
        edge_terrain: FloatArray,
        centre_heights: FloatArray,
        projection: PolylineProjection,
        road: Road,
    ) -> FloatArray:
        half_width = road.width / 2.0
        surface = self._surface(centre_heights, projection, road)
        edge = np.maximum(projection.distances - half_width, 0.0)
        offset = self._blend(terrain - surface, edge_terrain - surface, edge)
        return np.asarray(
            surface + np.clip(offset, -self._steepest_fill(road) * edge, self._shoulder.steepest_cut() * edge),
            dtype=np.float64,
        )

    def _blend(self, difference: FloatArray, edge_difference: FloatArray, edge: FloatArray) -> FloatArray:
        cap = self._shoulder.width * SHOULDER_BLEND_MAX_GRADE
        mismatch = np.clip(edge_difference, -cap, cap)
        blended = mismatch * np.minimum(edge / self._shoulder.width, 1.0)
        rise = difference - mismatch
        return np.asarray(
            np.clip(difference, blended + np.minimum(rise, 0.0), blended + np.maximum(rise, 0.0)),
            dtype=np.float64,
        )
