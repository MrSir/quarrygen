import math

from quarrygen.constants import ROCK_SPACING_MIN_CELL
from quarrygen.services.geometry.arrays import FloatArray


class RockSpacing:
    def __init__(self, largest_size: float, smallest_cell: float = ROCK_SPACING_MIN_CELL) -> None:
        self._cell = max(smallest_cell, largest_size)
        self._placed: dict[tuple[int, int], list[tuple[float, float, float]]] = {}

    def allows(self, point: FloatArray, size: float) -> bool:
        if not all(math.isfinite(value) for value in (*point, size)):
            return False
        column, row = self._key(point)
        return all(
            math.dist(point, (x, y)) >= (size + other) / 2.0
            for near_column in range(column - 1, column + 2)
            for near_row in range(row - 1, row + 2)
            for x, y, other in self._placed.get((near_column, near_row), ())
        )

    def add(self, point: FloatArray, size: float) -> None:
        self._placed.setdefault(self._key(point), []).append((float(point[0]), float(point[1]), size))

    def _key(self, point: FloatArray) -> tuple[int, int]:
        return math.floor(point[0] / self._cell), math.floor(point[1] / self._cell)
