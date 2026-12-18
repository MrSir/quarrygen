import math
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import ROAD_SAMPLE_SPACING, TRAIL_PATH_NAME, TRAIL_SPUR_SUFFIX
from quarrygen.services.forest.forest_mask import ForestPaths, ViewpointGeometry
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.polyline import cumulative_lengths, resample_polyline, truncate_polyline
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.layout.quarry_layout import Forest, Trail
from quarrygen.services.roads.road import HeightSource, Road
from quarrygen.services.roads.road_carver import GridWindows
from quarrygen.services.roads.road_footprint import SurfaceArea


@dataclass(frozen=True, eq=False)
class TrailResult:
    heights: FloatArray
    areas: tuple[SurfaceArea, ...]


class GradeLimited:
    def __init__(self, terrain: HeightSource, max_grade: float, pins: tuple[Road, ...], crossfall: float) -> None:
        self._terrain = terrain
        self._max_grade = max_grade
        self._pins = pins
        self._crossfall = crossfall

    def heights(self, centreline: FloatArray) -> FloatArray:
        stations = cumulative_lengths(centreline)
        rises = self._max_grade * np.abs(stations[:, np.newaxis] - stations[np.newaxis, :])
        terrain = self._terrain.evaluate(centreline)
        smooth = (np.min(terrain + rises, axis=1) + np.max(terrain - rises, axis=1)) / 2.0
        pinned, values = self._pinned(centreline)
        if not pinned.any():
            return np.asarray(smooth, dtype=np.float64)
        floor = np.max(values[pinned] - rises[:, pinned], axis=1)
        ceiling = np.min(values[pinned] + rises[:, pinned], axis=1)
        if np.any(floor > ceiling):
            raise ValueError(f"the trail cannot meet the roads it joins within a grade of {self._max_grade}")
        return np.asarray(np.clip(smooth, floor, ceiling), dtype=np.float64)

    def _pinned(self, centreline: FloatArray) -> tuple[BoolArray, FloatArray]:
        pinned = np.zeros(len(centreline), dtype=np.bool_)
        values = np.zeros(len(centreline))
        for road in self._pins:
            projection = PolylineDistance(road.centreline).project(centreline, road.width / 2.0)
            on_road = (projection.distances <= road.width / 2.0) & ~pinned
            surface = np.interp(projection.stations, road.stations(), road.heights())
            values[on_road] = (surface - self._crossfall * projection.distances)[on_road]
            pinned |= on_road
        return pinned, values


class GridHeights:
    def __init__(self, heights: FloatArray, spacing: float) -> None:
        self._sampler = GridSampler(heights, spacing)

    def evaluate(self, points: FloatArray) -> FloatArray:
        return self._sampler.sample(points)


class TrailCarver:
    def __init__(self, forest: Forest, crossfall: float, spacing: float) -> None:
        self._forest = forest
        self._crossfall = crossfall
        self._spacing = spacing

    def carve(
        self, heights: FloatArray, paths: ForestPaths, roads: tuple[Road, ...], footprints: BoolArray, berms: BoolArray
    ) -> TrailResult:
        protected = footprints | berms
        trail = self._forest.trail
        main = self._road(TRAIL_PATH_NAME, paths.trail, heights, roads, self._crossfall)
        carved = self._bench(heights, main, trail, protected)
        junction = Road(main.name, main.surface, main.centreline, 2.0 * self._flat(), main.height_rule)
        spur_protected = protected | self._within(main.centreline, self._flat(), heights.shape)
        areas = [self._area(TRAIL_PATH_NAME, paths.trail, heights.shape)]
        for viewpoint in paths.viewpoints:
            spur = self._spur(viewpoint)
            clear = self._before_berm(spur, berms)
            if len(clear) > 1:
                road = self._road(
                    viewpoint.viewpoint.name + TRAIL_SPUR_SUFFIX, clear, carved, (*roads, junction), self._crossfall
                )
                carved = self._bench(carved, road, trail, spur_protected)
            areas.append(self._area(viewpoint.viewpoint.name + TRAIL_SPUR_SUFFIX, spur, heights.shape))
        return TrailResult(carved, tuple(areas))

    def _area(self, name: str, centreline: FloatArray, shape: tuple[int, ...]) -> SurfaceArea:
        trail = self._forest.trail
        return SurfaceArea(name, trail.surface, self._within(centreline, trail.width / 2.0, shape))

    def _within(self, centreline: FloatArray, reach: float, shape: tuple[int, ...]) -> BoolArray:
        window = GridWindows(shape, self._spacing).around(centreline, reach)
        mask = np.zeros(shape, dtype=np.bool_)
        mask[window.rows, window.columns] = (
            PolylineDistance(centreline).project(window.points, reach).distances <= reach
        )
        return mask

    def _flat(self) -> float:
        return max(self._forest.trail.width / 2.0, self._spacing * math.sqrt(2.0))

    def _road(
        self,
        name: str,
        centreline: FloatArray,
        heights: FloatArray,
        pins: tuple[Road, ...],
        crossfall: float,
    ) -> Road:
        trail = self._forest.trail
        rule = GradeLimited(GridHeights(heights, self._spacing), trail.max_grade, pins, crossfall)
        return Road(name, trail.surface, centreline, trail.width, rule)

    def _spur(self, viewpoint: ViewpointGeometry) -> FloatArray:
        points = resample_polyline(viewpoint.spur()[::-1], ROAD_SAMPLE_SPACING)
        length = float(cumulative_lengths(points)[-1]) - viewpoint.viewpoint.fence_offset
        return truncate_polyline(points, max(length, ROAD_SAMPLE_SPACING))

    def _before_berm(self, centreline: FloatArray, berms: BoolArray) -> FloatArray:
        vertices = np.rint(centreline / self._spacing).astype(int)
        rows = np.clip(vertices[:, 1], 0, berms.shape[0] - 1)
        columns = np.clip(vertices[:, 0], 0, berms.shape[1] - 1)
        inside = berms[rows, columns]
        return centreline[: int(np.argmax(inside))] if inside.any() else centreline

    def _bench(self, heights: FloatArray, road: Road, trail: Trail, protected: BoolArray) -> FloatArray:
        reach = self._flat() + trail.blend
        window = GridWindows(heights.shape, self._spacing).around(road.centreline, reach)
        projection = PolylineDistance(road.centreline).project(window.points, reach)
        target = np.interp(projection.stations, road.stations(), road.heights())
        weight = np.clip((reach - projection.distances) / trail.blend, 0.0, 1.0)
        carved = np.array(heights, dtype=np.float64)
        terrain = carved[window.rows, window.columns]
        shaped = terrain + weight * (target - terrain)
        carved[window.rows, window.columns] = np.where(protected[window.rows, window.columns], terrain, shaped)
        return carved
