import math
from dataclasses import dataclass

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.quarry_layout import BoulderPiece


@dataclass(frozen=True)
class Boulder:
    piece: str
    half_extents: tuple[float, float, float]
    scale: float
    yaw_degrees: float

    @staticmethod
    def of_size(piece: BoulderPiece, size: float, yaw_degrees: float) -> "Boulder":
        scale = size / (2.0 * max(piece.half_extents))
        length, width, height = piece.half_extents
        return Boulder(piece.name, (length * scale, width * scale, height * scale), scale, yaw_degrees)

    @property
    def size(self) -> float:
        return 2.0 * max(self.half_extents)

    @property
    def height(self) -> float:
        return 2.0 * self.half_extents[2]


@dataclass(frozen=True, eq=False)
class Footprint:
    rows: slice
    columns: slice
    rises: FloatArray

    def rest(self, surface: FloatArray) -> float:
        return float(np.max(surface[self.rows, self.columns] + self.rises))


class BoulderPile:
    def __init__(self, dirt: FloatArray, inside: BoolArray, spacing: float) -> None:
        self.dirt = dirt
        self.rocks = np.full(dirt.shape, -np.inf)
        self.inside = inside
        self._spacing = spacing
        self._covered = 0
        self._area = int(np.count_nonzero(inside))

    def footprint(self, boulder: Boulder, node: int) -> Footprint:
        row, column = divmod(node, self.dirt.shape[1])
        length, width, height = boulder.half_extents
        rows, columns = self.window(node, 2.0 * max(length, width) + self._spacing)
        x = (np.arange(columns.start, columns.stop) - column)[np.newaxis, :] * self._spacing
        y = (np.arange(rows.start, rows.stop) - row)[:, np.newaxis] * self._spacing
        yaw = math.radians(boulder.yaw_degrees)
        along = (x * math.cos(yaw) + y * math.sin(yaw)) / length
        across = (y * math.cos(yaw) - x * math.sin(yaw)) / width
        shares = 1.0 - along**2 - across**2
        rises = np.where(shares > 0.0, height * np.sqrt(np.maximum(shares, 0.0)), -np.inf)
        return Footprint(rows, columns, rises)

    def add(self, footprint: Footprint, centre_height: float) -> None:
        window = (footprint.rows, footprint.columns)
        before = self._covered_in(window)
        self.rocks[window] = np.maximum(self.rocks[window], centre_height + footprint.rises)
        self._covered += self._covered_in(window) - before

    def covers(self, node: int) -> bool:
        return bool(self.rocks.flat[node] > self.dirt.flat[node])

    def bare(self) -> BoolArray:
        return np.asarray(self.inside & ~(self.rocks > self.dirt), dtype=np.bool_)

    def bare_every(self, step: float) -> BoolArray:
        stride = max(1, int(step / self._spacing))
        chosen = np.zeros_like(self.inside)
        chosen[::stride, ::stride] = self.bare()[::stride, ::stride]
        return chosen

    def openness(self, node: int, size: float) -> float:
        window = self.window(node, size)
        return 1.0 - float(np.mean(self.rocks[window] > self.dirt[window]))

    def window(self, node: int, size: float) -> tuple[slice, slice]:
        row, column = divmod(node, self.dirt.shape[1])
        reach = round(size / 2.0 / self._spacing)
        return (
            slice(max(row - reach, 0), min(row + reach + 1, self.dirt.shape[0])),
            slice(max(column - reach, 0), min(column + reach + 1, self.dirt.shape[1])),
        )

    def coverage(self) -> float:
        return self._covered / self._area

    def _covered_in(self, window: tuple[slice, slice]) -> int:
        return int(np.count_nonzero((self.rocks[window] > self.dirt[window]) & self.inside[window]))
