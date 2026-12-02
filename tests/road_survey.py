import math
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.layout.quarry_layout import Shoulder
from quarrygen.services.roads.road import HeightSource, Road


class GridSampler:
    def __init__(self, heights: FloatArray, spacing: float) -> None:
        self._heights = heights
        self._spacing = spacing

    def sample(self, points: FloatArray) -> FloatArray:
        scaled = np.asarray(points, dtype=np.float64) / self._spacing
        lower = np.floor(scaled).astype(np.int64)
        fraction = scaled - lower
        columns, rows = lower[..., 0], lower[..., 1]
        across, along = fraction[..., 0], fraction[..., 1]
        grid = self._heights
        return np.asarray(
            grid[rows, columns] * (1.0 - across) * (1.0 - along)
            + grid[rows, columns + 1] * across * (1.0 - along)
            + grid[rows + 1, columns] * (1.0 - across) * along
            + grid[rows + 1, columns + 1] * across * along,
            dtype=np.float64,
        )


class CarvedGrades:
    def __init__(self, sampler: GridSampler, baseline: float, spacing: float) -> None:
        self._sampler = sampler
        self._baseline = baseline
        self._spacing = spacing

    def grades(self, road: Road) -> FloatArray:
        stations = np.arange(road.width, road.length() - road.width - self._baseline, self._spacing)
        starts = np.array([road.point_at(float(station)) for station in stations])
        ends = np.array([road.point_at(float(station) + self._baseline) for station in stations])
        return (self._sampler.sample(starts) - self._sampler.sample(ends)) / self._baseline


@dataclass(frozen=True)
class RoadNeighbourhood:
    rows: slice
    columns: slice
    distances: FloatArray
    stations: FloatArray
    between_ends: BoolArray


class RoadNeighbourhoods:
    def __init__(self, shape: tuple[int, ...], spacing: float) -> None:
        self._shape = shape
        self._spacing = spacing

    def around(self, road: Road, reach: float) -> RoadNeighbourhood:
        lower = np.maximum(np.floor((road.centreline.min(axis=0) - reach) / self._spacing).astype(int), 0)
        upper = np.ceil((road.centreline.max(axis=0) + reach) / self._spacing).astype(int) + 1
        columns = slice(int(lower[0]), min(self._shape[1], int(upper[0])))
        rows = slice(int(lower[1]), min(self._shape[0], int(upper[1])))
        xs = np.arange(columns.start, columns.stop) * self._spacing
        ys = np.arange(rows.start, rows.stop) * self._spacing
        points = np.stack(np.meshgrid(xs, ys), axis=-1)
        projection = PolylineDistance(road.centreline).project(points, reach)
        return RoadNeighbourhood(rows, columns, projection.distances, projection.stations, road.between_ends(points))


class RoadSurvey:
    def __init__(
        self,
        carved: FloatArray,
        bare: FloatArray,
        footprints: dict[str, BoolArray],
        spacing: float,
    ) -> None:
        self._carved = carved
        self._bare = bare
        self._footprints = footprints
        self._spacing = spacing
        self._neighbourhoods = RoadNeighbourhoods(carved.shape, spacing)

    def crossfalls(self, road: Road) -> FloatArray:
        near = self._neighbourhoods.around(road, road.width / 2.0)
        own = self._own(road.name)[near.rows, near.columns]
        inner = own & (near.distances >= self._spacing) & (near.distances <= road.width / 2.0)
        centre = np.interp(near.stations, road.stations(), road.heights())
        carved = self._carved[near.rows, near.columns]
        return np.asarray(((centre - carved) / np.where(inner, near.distances, 1.0))[inner], dtype=np.float64)

    def surface_heights(self, road: Road) -> FloatArray:
        return np.asarray(self._carved[self._own(road.name)], dtype=np.float64)

    def shoulder_excess(self, road: Road, shoulder: Shoulder) -> FloatArray:
        half_width = road.width / 2.0
        near = self._neighbourhoods.around(road, half_width + shoulder.width + self._spacing)
        any_footprint = self._union(self._footprints)[near.rows, near.columns]
        band = (
            (near.distances > half_width)
            & (near.distances <= half_width + shoulder.width)
            & near.between_ends
            & ~any_footprint
        )
        allowed = self._own(road.name)[near.rows, near.columns] | band
        carved = self._carved[near.rows, near.columns]
        bare = self._bare[near.rows, near.columns]
        return np.concatenate(
            [self._axis_excess(carved, bare, allowed, band, axis, shoulder.slope) for axis in (0, 1)],
        )

    def _axis_excess(
        self,
        carved: FloatArray,
        bare: FloatArray,
        allowed: BoolArray,
        band: BoolArray,
        axis: int,
        slope: float,
    ) -> FloatArray:
        first = [slice(None), slice(None)]
        second = [slice(None), slice(None)]
        first[axis] = slice(None, -1)
        second[axis] = slice(1, None)
        head, tail = tuple(first), tuple(second)
        pairs = allowed[head] & allowed[tail] & (band[head] | band[tail])
        carved_steps = np.abs(carved[tail] - carved[head]) / self._spacing
        bare_steps = np.abs(bare[tail] - bare[head]) / self._spacing
        return np.asarray((carved_steps - np.maximum(slope, bare_steps))[pairs], dtype=np.float64)

    def _own(self, name: str) -> BoolArray:
        others = {key: mask for key, mask in self._footprints.items() if key != name}
        return np.asarray(self._footprints[name] & ~self._union(others), dtype=np.bool_)

    def _union(self, masks: dict[str, BoolArray]) -> BoolArray:
        union = np.zeros(self._carved.shape, dtype=np.bool_)
        for mask in masks.values():
            union |= mask
        return union


class JunctionSurvey:
    def closest_approach(self, first: Road, second: Road) -> tuple[float, float]:
        projection = PolylineDistance(second.centreline).project(first.centreline, math.inf)
        nearest = int(np.argmin(projection.distances))
        height_gap = float(first.heights()[nearest]) - second.height_at(float(projection.stations[nearest]))
        return float(projection.distances[nearest]), height_gap


class RoadGraph:
    def __init__(self, junctions: Iterable[tuple[str, str]]) -> None:
        self._neighbours: dict[str, set[str]] = {}
        for first, second in junctions:
            self._neighbours.setdefault(first, set()).add(second)
            self._neighbours.setdefault(second, set()).add(first)

    def reachable_from(self, start: str) -> set[str]:
        found = {start}
        waiting = [start]
        while waiting:
            for neighbour in self._neighbours.get(waiting.pop(), set()) - found:
                found.add(neighbour)
                waiting.append(neighbour)
        return found


class LevelAcrossRoad:
    def __init__(self, terrain: HeightSource, lateral_steps: int) -> None:
        self._terrain = terrain
        self._lateral_steps = lateral_steps

    def deviations(self, road: Road, level: float) -> FloatArray:
        vertices = road.centreline[:-1]
        tangents = np.roll(vertices, -1, axis=0) - np.roll(vertices, 1, axis=0)
        normals = np.stack([-tangents[:, 1], tangents[:, 0]], axis=-1) / np.linalg.norm(tangents, axis=1)[:, np.newaxis]
        offsets = np.linspace(-road.width / 2.0, road.width / 2.0, self._lateral_steps)
        points = vertices[:, np.newaxis, :] + offsets[np.newaxis, :, np.newaxis] * normals[:, np.newaxis, :]
        return np.asarray(np.max(np.abs(self._terrain.evaluate(points) - level), axis=1), dtype=np.float64)


class PitAngles:
    def __init__(self, centre: FloatArray) -> None:
        self._centre = centre

    def between(self, first: FloatArray, second: FloatArray) -> float:
        first_offset = first - self._centre
        second_offset = second - self._centre
        cross = first_offset[0] * second_offset[1] - first_offset[1] * second_offset[0]
        return abs(math.degrees(math.atan2(cross, float(first_offset @ second_offset))))
