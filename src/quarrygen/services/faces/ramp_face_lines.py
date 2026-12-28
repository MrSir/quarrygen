from dataclasses import dataclass

import numpy as np

from quarrygen.constants import BENCH_LINE_WINDOW, BENCH_WALL_MARGIN, WALL_MIN_HEIGHT
from quarrygen.services.faces.bench_edges import BenchEdgeFinder, BenchEdges
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import BoolArray, FloatArray, IndexArray
from quarrygen.services.geometry.polyline import MovingAverage
from quarrygen.services.roads.normal_lines import NormalLines
from quarrygen.services.roads.ramp_bench import Bench


@dataclass(frozen=True, eq=False)
class BenchSide:
    toe_offsets: FloatArray
    lip_offsets: FloatArray
    toe_heights: FloatArray
    lip_heights: FloatArray
    moved: BoolArray

    def picked(self, indices: IndexArray) -> "BenchSide":
        return BenchSide(
            self.toe_offsets[indices],
            self.lip_offsets[indices],
            self.toe_heights[indices],
            self.lip_heights[indices],
            self.moved[indices],
        )


@dataclass(frozen=True, eq=False)
class CutLip:
    face: int
    points: FloatArray
    clockwise: bool
    setback: float


class RampFaceLines:
    def __init__(self, lines: NormalLines, edges: BenchEdgeFinder, cut_slope: float, fill_slope: float) -> None:
        self._lines = lines
        self._edges = edges
        self._cut_slope = cut_slope
        self._fill_slope = fill_slope

    def spiral(self, line: FaceLine, bench: Bench) -> FaceLine:
        edges = self._edges.find(bench.road)
        order, crossed = self._order(edges, bench.clockwise)
        cut, filled = self.cut_side(line, edges).picked(order), self.open_side(line, edges).picked(order[:crossed])
        indices = np.concatenate([order, order[:crossed]])
        return FaceLine(
            self._lines.points(indices, self._joined(cut.toe_offsets, filled.toe_offsets)),
            self._lines.points(indices, self._joined(cut.lip_offsets, filled.lip_offsets)),
            self._inward(indices),
            self._joined(cut.toe_heights, filled.toe_heights),
            self._joined(cut.lip_heights, filled.lip_heights),
        )

    @staticmethod
    def _joined(cut: FloatArray, filled: FloatArray) -> FloatArray:
        return MovingAverage(BENCH_LINE_WINDOW).open(np.concatenate([cut, filled]))

    def cut_lip(self, line: FaceLine, bench: Bench) -> CutLip:
        edges = self._edges.find(bench.road)
        order, crossed = self._order(edges, bench.clockwise)
        cut = self.cut_side(line, edges).picked(order[:crossed])
        kept = cut.moved & (cut.lip_heights - cut.toe_heights >= WALL_MIN_HEIGHT)
        setback = np.max(self._bare(line).lip_offsets[order[:crossed][kept]] - cut.lip_offsets[kept], initial=0.0)
        points = self._lines.points(order[:crossed][kept], cut.lip_offsets[kept])
        return CutLip(bench.face, points, bench.clockwise, float(setback))

    def cut_side(self, line: FaceLine, edges: BenchEdges) -> BenchSide:
        bare = self._bare(line)
        toe_offsets = edges.wall_offsets + BENCH_WALL_MARGIN
        moved = edges.crossed & (toe_offsets < bare.toe_offsets)
        toe_heights = np.where(moved, np.minimum(edges.wall_heights, bare.lip_heights), bare.toe_heights)
        toe_offsets = np.where(moved, toe_offsets, bare.toe_offsets)
        run = (bare.lip_heights - toe_heights) / self._cut_slope
        lip_offsets = np.where(moved, toe_offsets - run, bare.lip_offsets)
        return BenchSide(toe_offsets, lip_offsets, toe_heights, bare.lip_heights, moved)

    def open_side(self, line: FaceLine, edges: BenchEdges) -> BenchSide:
        bare = self._bare(line)
        lip_offsets = edges.open_offsets + BENCH_WALL_MARGIN
        moved = edges.crossed & (lip_offsets > bare.lip_offsets)
        lip_heights = np.where(moved, np.maximum(edges.open_heights, bare.toe_heights), bare.lip_heights)
        lip_offsets = np.where(moved, lip_offsets, bare.lip_offsets)
        run = (lip_heights - bare.toe_heights) / self._fill_slope
        toe_offsets = np.where(moved, lip_offsets + run, bare.toe_offsets)
        return BenchSide(toe_offsets, lip_offsets, bare.toe_heights, lip_heights, moved)

    def _bare(self, line: FaceLine) -> BenchSide:
        rims = self._lines.points(self._lines.ring(), np.zeros(len(line.toe)))
        toe_offsets, lip_offsets = (
            np.sum((points - rims) * line.inward, axis=1)[:-1] for points in (line.toe, line.lip)
        )
        still = np.zeros(self._lines.count, dtype=np.bool_)
        return BenchSide(toe_offsets, lip_offsets, line.toe_heights[:-1], line.lip_heights[:-1], still)

    def _order(self, edges: BenchEdges, clockwise: bool) -> tuple[IndexArray, int]:
        if not np.any(edges.crossed) or np.all(edges.crossed):
            raise ValueError("a ramp bench must cross some, but not all, of the pit's edge")
        order = self._lines.walk(int(np.argmin(edges.crossed)), self._lines.count, clockwise)
        order = np.roll(order, -int(np.argmax(edges.crossed[order])))
        return order, int(np.flatnonzero(edges.crossed[order])[-1]) + 1

    def _inward(self, indices: IndexArray) -> FloatArray:
        ones = np.ones(len(indices))
        return np.asarray(self._lines.points(indices, ones) - self._lines.points(indices, 0.0 * ones), dtype=np.float64)
