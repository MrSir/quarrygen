import numpy as np

from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.geometry.lattice_hash import LatticeHash
from quarrygen.services.layout.quarry_layout import NoiseLayer
from quarrygen.services.profile.value_noise import ValueNoise2D


def whole_cells(loop: float, size: float) -> int:
    return max(1, round(loop / size))


class WallNoise:
    def __init__(self, layer: NoiseLayer, loop: float) -> None:
        columns = whole_cells(loop, layer.wavelength)
        self._scale = columns * layer.wavelength / loop
        self._noise = ValueNoise2D(layer, columns)

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        return self._noise.evaluate(np.stack([stations * self._scale, heights], axis=-1))


class JitteredCells:
    def __init__(self, seed: int, size: float, jitter: float, loop: float | None = None) -> None:
        self._count = None if loop is None else whole_cells(loop, size)
        self._size = size if loop is None or self._count is None else loop / self._count
        self._jitter = jitter
        self._hash = LatticeHash(seed)

    def locate(self, positions: FloatArray, rows: Int64Array) -> tuple[Int64Array, FloatArray]:
        cells = np.floor(positions / self._size).astype(np.int64)
        cells = np.where(positions < self._edge(cells, rows), cells - 1, cells)
        cells = np.where(positions >= self._edge(cells + 1, rows), cells + 1, cells)
        inset = np.minimum(positions - self._edge(cells, rows), self._edge(cells + 1, rows) - positions)
        return self._wrapped(cells), np.asarray(inset, dtype=np.float64)

    def _edge(self, cells: Int64Array, rows: Int64Array) -> FloatArray:
        shift = self._jitter * self._hash.signed(self._wrapped(cells), rows) / 2.0
        return np.asarray((cells + shift) * self._size, dtype=np.float64)

    def _wrapped(self, cells: Int64Array) -> Int64Array:
        return cells if self._count is None else np.asarray(cells % self._count, dtype=np.int64)
