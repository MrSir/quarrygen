import math
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    WALL_BACK_SEGMENTS,
    WALL_BLOCK,
    WALL_CREST_IMPORTANCE,
    WALL_EDGE_STEPS,
)
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.quarry_layout import QuarryWalls
from quarrygen.services.walls.bisection_grid import BisectionGrid
from quarrygen.services.walls.wall_mesh import BackSteps, WallMesh, WallShell
from quarrygen.services.walls.wall_runs import WallSpan
from quarrygen.services.walls.wall_styles import WallStyles
from quarrygen.services.walls.wall_surface import WallSurfaceBuilder


@dataclass(frozen=True, eq=False)
class WallSection:
    name: str
    styles: tuple[str, ...]
    lods: tuple[WallMesh, ...]


class WallSectionBuilder:
    def __init__(self, walls: QuarryWalls, surfaces: WallSurfaceBuilder) -> None:
        self._walls = walls
        self._surfaces = surfaces

    def build(self, span: WallSpan, highest_rise: float) -> WallSection:
        rows = self._cells(highest_rise + self._walls.foot_depth)
        columns = self._cells(span.end - span.start)
        surface = self._surfaces.build(span, rows, columns)
        grid = BisectionGrid(rows, columns, WALL_BLOCK)
        steps = tuple(self._back_step((span.end - span.start) / columns, segment) for segment in WALL_BACK_SEGMENTS)
        shells = tuple(WallShell(surface, grid, BackSteps(steps[-1], step)) for step in steps)
        return WallSection(
            span.name,
            WallStyles.names(surface.styles),
            tuple(
                shell.mesh(self.lod(grid, shell, surface.points, step, target))
                for shell, step, target in zip(shells, WALL_EDGE_STEPS, self._walls.triangles, strict=True)
            ),
        )

    @staticmethod
    def _back_step(cell: float, segment: float) -> int:
        step = WALL_BLOCK
        while step > 1 and step * cell > segment:
            step //= 2
        return step

    def _cells(self, length: float) -> int:
        return WALL_BLOCK * max(1, math.ceil(length / self._walls.spacing / WALL_BLOCK))

    def lod(self, grid: BisectionGrid, shell: WallShell, points: FloatArray, step: int, target: int) -> BoolArray:
        permitted = self._permitted(grid.shape, step)
        errors = np.where(grid.allowed(permitted), grid.errors(points), 0.0)
        errors[-1] *= WALL_CREST_IMPORTANCE
        importance = grid.spread_up(np.where(self._shared_edge(grid.shape, step), np.inf, errors))
        first = self._most_important(grid, importance, permitted, target)
        return self._most_important(grid, importance, permitted, target - shell.cap_triangle_count(first))

    @staticmethod
    def _most_important(grid: BisectionGrid, importance: FloatArray, permitted: BoolArray, target: int) -> BoolArray:
        order = np.argsort(-importance, axis=None, kind="stable")
        ranked = importance.ravel()[order]
        counts = grid.base_triangle_count() + np.cumsum(grid.split_gain().ravel()[order])
        kept = min(int(np.searchsorted(counts, target, side="right")), len(ranked) - 1)
        return grid.active(importance, min(float(ranked[kept]), np.finfo(np.float64).max), permitted)

    @staticmethod
    def _shared_edge(shape: tuple[int, int], step: int) -> BoolArray:
        shared = np.zeros(shape, dtype=np.bool_)
        shared[::step, 0] = True
        shared[::step, -1] = True
        return shared

    @staticmethod
    def _permitted(shape: tuple[int, int], step: int) -> BoolArray:
        permitted = np.ones(shape, dtype=np.bool_)
        permitted[:, [0, -1]] = False
        permitted[::step, 0] = True
        permitted[::step, -1] = True
        return permitted
