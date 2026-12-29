from dataclasses import dataclass

import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON
from quarrygen.services.geometry.arrays import BoolArray, FloatArray, Int64Array
from quarrygen.services.walls.bisection_grid import BisectionGrid
from quarrygen.services.walls.cap_triangles import CapTriangulator
from quarrygen.services.walls.wall_surface import WallSurface

UP = np.array([0.0, 0.0, 1.0])


@dataclass(frozen=True, eq=False)
class WallMesh:
    vertices: FloatArray
    normals: FloatArray
    uvs: FloatArray
    styles: FloatArray
    crest_depths: FloatArray
    triangles: Int64Array


@dataclass(frozen=True, eq=False)
class BoundarySide:
    rows: Int64Array
    columns: Int64Array
    shares: Int64Array


@dataclass(frozen=True)
class BackSteps:
    rows: int
    columns: int


class WallShell:
    def __init__(self, surface: WallSurface, grid: BisectionGrid, back_steps: BackSteps) -> None:
        self._surface = surface
        self._grid = grid
        self._back_steps = back_steps
        self._mirrored = self._is_mirrored()

    def mesh(self, active: BoolArray) -> WallMesh:
        parts = (self._front(active), self._back(), *(self._strip(active, side) for side in range(4)))
        return self._joined(parts)

    def cap_triangle_count(self, active: BoolArray) -> int:
        rows, columns = (count - 1 for count in self._grid.shape)
        back_rows, back_columns = rows // self._back_steps.rows, columns // self._back_steps.columns
        front = sum(len(self._front_side(active, side).shares) - 1 for side in range(4))
        return 2 * back_rows * back_columns + front + 2 * (back_rows + back_columns)

    def _is_mirrored(self) -> bool:
        across, outward = self._surface.along[0], self._surface.outward[0]
        return bool(across[1] * outward[0] - across[0] * outward[1] < 0.0)

    def _front(self, active: BoolArray) -> WallMesh:
        corners = self._grid.triangles(active)
        return self._picked(corners, self._surface.points, self._front_normals(corners))

    def _front_normals(self, corners: Int64Array) -> FloatArray:
        places = self._surface.points[corners[..., 0], corners[..., 1]]
        faces = np.cross(places[:, 1] - places[:, 0], places[:, 2] - places[:, 0])
        summed = np.zeros(self._surface.points.shape)
        for corner in range(3):
            np.add.at(summed, (corners[:, corner, 0], corners[:, corner, 1]), -faces if self._mirrored else faces)
        lengths = np.linalg.norm(summed, axis=-1, keepdims=True)
        normals = np.where(
            lengths > GEOMETRY_EPSILON, summed / np.maximum(lengths, GEOMETRY_EPSILON), self._surface.normals
        )
        normals[:, [0, -1]] = self._surface.normals[:, [0, -1]]
        return np.asarray(normals, dtype=np.float64)

    def _back(self) -> WallMesh:
        rows, columns = self._grid.shape
        steps = self._back_steps
        low_rows, low_columns = np.meshgrid(
            np.arange(0, rows - 1, steps.rows), np.arange(0, columns - 1, steps.columns), indexing="ij"
        )
        corner = np.stack([low_rows.ravel(), low_columns.ravel()], axis=-1)
        across, up = np.array([0, steps.columns]), np.array([steps.rows, 0])
        corners = np.concatenate([
            np.stack([corner, corner + up, corner + across], axis=1),
            np.stack([corner + across, corner + up, corner + up + across], axis=1),
        ])
        normals = np.concatenate([-self._surface.outward, np.zeros((columns, 1))], axis=1)
        return self._picked(corners, self._surface.back, np.broadcast_to(normals, self._surface.back.shape))

    def _picked(self, corners: Int64Array, points: FloatArray, normals: FloatArray) -> WallMesh:
        columns = self._grid.shape[1]
        used, triangles = np.unique(corners[..., 0] * columns + corners[..., 1], return_inverse=True)
        rows, places = np.divmod(used, columns)
        return WallMesh(
            points[rows, places],
            normals[rows, places],
            self._surface.uvs[rows, places],
            self._surface.styles[rows, places],
            self._surface.crest_depths[rows, places],
            np.asarray(triangles.reshape(-1, 3), dtype=np.int64),
        )

    def _strip(self, active: BoolArray, side: int) -> WallMesh:
        front, back = self._front_side(active, side), self._back_side(side)
        vertices = np.concatenate([
            self._surface.points[front.rows, front.columns],
            self._surface.back[back.rows, back.columns],
        ])
        rows, columns = np.concatenate([front.rows, back.rows]), np.concatenate([front.columns, back.columns])
        return WallMesh(
            vertices,
            np.broadcast_to(self._side_normal(side), vertices.shape),
            self._surface.uvs[rows, columns],
            self._surface.styles[rows, columns],
            self._surface.crest_depths[rows, columns],
            self._cap_triangles(front, back, side),
        )

    def _side_normal(self, side: int) -> FloatArray:
        along = np.array([*self._surface.along[0 if side == 3 else -1], 0.0])
        return (-UP, along, UP, -along)[side]

    def _front_side(self, active: BoolArray, side: int) -> BoundarySide:
        last_row, last_column = (count - 1 for count in self._grid.shape)
        line = (active[0], active[:, last_column], active[last_row], active[:, 0])[side]
        return self._side(np.flatnonzero(line).astype(np.int64), side)

    def _back_side(self, side: int) -> BoundarySide:
        length = self._grid.shape[1 - side % 2] - 1
        step = self._back_steps.columns if side % 2 == 0 else self._back_steps.rows
        return self._side(np.arange(0, length + 1, step, dtype=np.int64), side)

    def _side(self, places: Int64Array, side: int) -> BoundarySide:
        last_row, last_column = (count - 1 for count in self._grid.shape)
        ordered = places if side < 2 else places[::-1]
        fixed = np.full(len(ordered), (0, last_column, last_row, 0)[side], dtype=np.int64)
        shares = np.abs(ordered - ordered[0])
        rows, columns = (fixed, ordered) if side % 2 == 0 else (ordered, fixed)
        return BoundarySide(rows, columns, shares)

    def _cap_triangles(self, front: BoundarySide, back: BoundarySide, side: int) -> Int64Array:
        outlines = self._outline(self._surface.points, front, side), self._outline(self._surface.back, back, side)
        return CapTriangulator(*outlines).triangles()

    def _outline(self, points: FloatArray, line: BoundarySide, side: int) -> FloatArray:
        places = points[line.rows, line.columns]
        origin_rows = line.rows if side % 2 == 0 else np.zeros_like(line.rows)
        behind = places[:, :2] - self._surface.back[origin_rows, line.columns, :2]
        reach = np.sum(behind * self._surface.outward[line.columns], axis=1)
        return np.stack([self._progress(places, line, side), reach], axis=-1)

    @staticmethod
    def _progress(places: FloatArray, line: BoundarySide, side: int) -> FloatArray:
        along = line.shares if side % 2 == 0 else (2 - side) * places[:, 2]
        return np.asarray(along, dtype=np.float64)

    def _joined(self, parts: tuple[WallMesh, ...]) -> WallMesh:
        starts = np.cumsum([0, *(len(part.vertices) for part in parts)])
        triangles = np.concatenate([part.triangles + start for part, start in zip(parts, starts[:-1], strict=True)])
        return WallMesh(
            np.concatenate([part.vertices for part in parts]),
            np.concatenate([part.normals for part in parts]),
            np.concatenate([part.uvs for part in parts]),
            np.concatenate([part.styles for part in parts]),
            np.concatenate([part.crest_depths for part in parts]),
            triangles[:, ::-1] if self._mirrored else triangles,
        )
