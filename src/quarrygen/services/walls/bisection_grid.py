from dataclasses import dataclass

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray, Int64Array


@dataclass(frozen=True, eq=False)
class SplitLevel:
    rows: Int64Array
    columns: Int64Array
    ends: Int64Array
    parents: Int64Array


class BisectionGrid:
    def __init__(self, rows: int, columns: int, block: int) -> None:
        if block < 2 or block & (block - 1):
            raise ValueError(f"bisection block must be a power of 2 and at least 2, is {block}")
        if rows < block or columns < block or rows % block or columns % block:
            raise ValueError(f"bisection grid of {rows} x {columns} cells is not a whole number of {block} cell blocks")
        self._rows = rows
        self._columns = columns
        self._block = block
        self._levels = self._split_levels()

    @property
    def shape(self) -> tuple[int, int]:
        return self._rows + 1, self._columns + 1

    def errors(self, points: FloatArray) -> FloatArray:
        errors = np.zeros(self.shape)
        for level in self._levels:
            middle = (self._gather(points, level.ends[0]) + self._gather(points, level.ends[1])) / 2.0
            errors[level.rows, level.columns] = np.linalg.norm(points[level.rows, level.columns] - middle, axis=-1)
        return errors

    def active(self, importance: FloatArray, threshold: float, allowed: BoolArray) -> BoolArray:
        return self.allowed(allowed) & self.closed(importance > threshold)

    def closed(self, wanted: BoolArray) -> BoolArray:
        active = np.array(wanted, dtype=np.bool_)
        active |= self._base()
        for level in reversed(self._levels):
            split = active[level.rows, level.columns]
            for parent in level.parents:
                inside = split & self._inside(parent)
                active[parent[0][inside], parent[1][inside]] = True
        return active

    def allowed(self, permitted: BoolArray) -> BoolArray:
        allowed = np.array(permitted, dtype=np.bool_)
        allowed |= self._base()
        for level in self._levels:
            kept = allowed[level.rows, level.columns]
            for parent in level.parents:
                inside = self._inside(parent)
                kept[inside] &= allowed[parent[0][inside], parent[1][inside]]
            allowed[level.rows, level.columns] = kept
        return allowed

    def spread_up(self, errors: FloatArray) -> FloatArray:
        importance = np.array(errors, dtype=np.float64)
        for level in reversed(self._levels):
            values = importance[level.rows, level.columns]
            for parent in level.parents:
                inside = self._inside(parent)
                np.maximum.at(importance, (parent[0][inside], parent[1][inside]), values[inside])
        return importance

    def accumulated(self, errors: FloatArray) -> FloatArray:
        below = np.zeros(self.shape)
        total = np.zeros(self.shape)
        for level in reversed(self._levels):
            values = errors[level.rows, level.columns] + below[level.rows, level.columns]
            total[level.rows, level.columns] = values
            for parent in level.parents:
                inside = self._inside(parent)
                np.maximum.at(below, (parent[0][inside], parent[1][inside]), values[inside])
        return total

    def interpolated(self, points: FloatArray, active: BoolArray) -> FloatArray:
        surface = np.array(points, dtype=np.float64)
        for level in self._levels:
            middle = (self._gather(surface, level.ends[0]) + self._gather(surface, level.ends[1])) / 2.0
            split = active[level.rows, level.columns]
            surface[level.rows, level.columns] = np.where(
                split[:, np.newaxis], points[level.rows, level.columns], middle
            )
        return surface

    def split_gain(self) -> Int64Array:
        gain = np.full(self.shape, 2, dtype=np.int64)
        gain[[0, -1], :] = 1
        gain[:, [0, -1]] = 1
        gain[self._base()] = 0
        return gain

    def base_triangle_count(self) -> int:
        return 4 * (self._rows // self._block) * (self._columns // self._block)

    def triangles(self, active: BoolArray) -> Int64Array:
        pending = self._base_triangles()
        finished = []
        while len(pending):
            start, end, apex = pending[:, 0], pending[:, 1], pending[:, 2]
            total = start + end
            whole = np.all(total % 2 == 0, axis=1)
            middle = total // 2
            split = whole & active[middle[:, 0], middle[:, 1]]
            finished.append(pending[~split])
            left = np.stack([apex, start, middle], axis=1)[split]
            right = np.stack([end, apex, middle], axis=1)[split]
            pending = np.concatenate([left, right])
        return np.concatenate(finished)

    def _base_triangles(self) -> Int64Array:
        size, half = self._block, self._block // 2
        rows, columns = np.meshgrid(np.arange(0, self._rows, size), np.arange(0, self._columns, size), indexing="ij")
        corner = np.stack([rows.ravel(), columns.ravel()], axis=-1)
        ring = np.array([[0, 0], [0, size], [size, size], [size, 0]])
        return np.concatenate([
            np.stack([corner + ring[side], corner + ring[(side + 1) % 4], corner + np.array([half, half])], axis=1)
            for side in range(4)
        ])

    def _base(self) -> BoolArray:
        mask = np.zeros(self.shape, dtype=np.bool_)
        half = self._block // 2
        mask[:: self._block, :: self._block] = True
        mask[half :: self._block, half :: self._block] = True
        return mask

    def _split_levels(self) -> tuple[SplitLevel, ...]:
        levels = []
        step = self._block // 2
        while step >= 1:
            if step < self._block // 2:
                levels.append(self._centres(step))
            levels.append(self._edges(step))
            step //= 2
        return tuple(levels)

    def _centres(self, step: int) -> SplitLevel:
        rows, columns = self._mesh(np.arange(step, self._rows, 2 * step), np.arange(step, self._columns, 2 * step))
        even = ((rows - step) // (2 * step) + (columns - step) // (2 * step)) % 2 == 0
        across = np.where(even, step, -step)
        return SplitLevel(
            rows,
            columns,
            self._pairs(rows - step, columns - across, rows + step, columns + across),
            self._pairs(rows - step, columns + across, rows + step, columns - across),
        )

    def _edges(self, step: int) -> SplitLevel:
        odd_rows, even_columns = self._mesh(
            np.arange(step, self._rows, 2 * step), np.arange(0, self._columns + 1, 2 * step)
        )
        even_rows, odd_columns = self._mesh(
            np.arange(0, self._rows + 1, 2 * step), np.arange(step, self._columns, 2 * step)
        )
        rows = np.concatenate([odd_rows, even_rows])
        columns = np.concatenate([even_columns, odd_columns])
        up = np.concatenate([np.full(len(odd_rows), step), np.zeros(len(even_rows), dtype=np.int64)])
        across = step - up
        return SplitLevel(
            rows,
            columns,
            self._pairs(rows - up, columns - across, rows + up, columns + across),
            self._pairs(rows - across, columns - up, rows + across, columns + up),
        )

    @staticmethod
    def _mesh(rows: Int64Array, columns: Int64Array) -> tuple[Int64Array, Int64Array]:
        grid = np.meshgrid(rows, columns, indexing="ij")
        return grid[0].ravel(), grid[1].ravel()

    @staticmethod
    def _pairs(
        first_rows: Int64Array, first_columns: Int64Array, last_rows: Int64Array, last_columns: Int64Array
    ) -> Int64Array:
        return np.array([[first_rows, first_columns], [last_rows, last_columns]], dtype=np.int64)

    @staticmethod
    def _gather(points: FloatArray, vertices: Int64Array) -> FloatArray:
        return points[vertices[0], vertices[1]]

    def _inside(self, vertices: Int64Array) -> BoolArray:
        return np.asarray(
            (vertices[0] >= 0) & (vertices[0] <= self._rows) & (vertices[1] >= 0) & (vertices[1] <= self._columns)
        )
