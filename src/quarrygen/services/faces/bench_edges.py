from dataclasses import dataclass

import numpy as np

from quarrygen.constants import BENCH_EDGE_REACH, BENCH_EDGE_SPACING
from quarrygen.services.geometry.arrays import BoolArray, FloatArray, IndexArray
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.roads.normal_lines import NormalLines
from quarrygen.services.roads.road import Road


@dataclass(frozen=True, eq=False)
class BenchEdges:
    crossed: BoolArray
    wall_offsets: FloatArray
    open_offsets: FloatArray
    wall_heights: FloatArray
    open_heights: FloatArray


class BenchEdgeFinder:
    def __init__(self, lines: NormalLines) -> None:
        self._lines = lines

    def find(self, road: Road) -> BenchEdges:
        half_width = road.width / 2.0
        offsets = np.arange(-BENCH_EDGE_REACH, BENCH_EDGE_REACH + BENCH_EDGE_SPACING, BENCH_EDGE_SPACING)
        indices = np.arange(self._lines.count)
        points = np.stack([self._lines.points(indices, np.full(len(indices), offset)) for offset in offsets], axis=1)
        projection = PolylineDistance(road.centreline).project(points, half_width + BENCH_EDGE_SPACING)
        inside = projection.distances <= half_width
        inside[:, [0, -1]] = False
        heights = np.interp(projection.stations, road.stations(), road.heights())
        first = np.argmax(inside, axis=1)
        last = inside.shape[1] - 1 - np.argmax(inside[:, ::-1], axis=1)
        return BenchEdges(
            np.any(inside, axis=1),
            self._crossing(offsets, projection.distances, half_width, indices, first, -1),
            self._crossing(offsets, projection.distances, half_width, indices, last, 1),
            heights[indices, first],
            heights[indices, last],
        )

    @staticmethod
    def _crossing(
        offsets: FloatArray, distances: FloatArray, half_width: float, rows: IndexArray, places: IndexArray, step: int
    ) -> FloatArray:
        beyond = np.clip(places + step, 0, len(offsets) - 1)
        inner, outer = distances[rows, places], distances[rows, beyond]
        rising = np.isfinite(inner) & np.isfinite(outer) & (outer > inner)
        rise = np.where(rising, outer, 1.0) - np.where(rising, inner, 0.0)
        share = np.where(rising, np.clip((half_width - np.where(rising, inner, 0.0)) / rise, 0.0, 1.0), 0.0)
        return np.asarray(offsets[places] + step * BENCH_EDGE_SPACING * share, dtype=np.float64)
