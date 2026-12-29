import numpy as np

from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.geometry.lattice_hash import LatticeHash
from quarrygen.services.layout.quarry_layout import NoiseLayer


class ValueNoise2D:
    def __init__(self, layer: NoiseLayer, columns: int | None = None) -> None:
        self._layer = layer
        self._columns = columns
        self._hash = LatticeHash(layer.seed)

    def evaluate(self, points: FloatArray) -> FloatArray:
        coordinates = np.asarray(points, dtype=np.float64)
        if self._layer.amplitude <= 0.0:
            return np.zeros(coordinates.shape[:-1])
        scaled = coordinates / self._layer.wavelength
        cells = np.floor(scaled)
        fade = self._fade(scaled - cells)
        ix = cells[..., 0].astype(np.int64)
        iy = cells[..., 1].astype(np.int64)
        south = self._lerp(self._lattice(ix, iy), self._lattice(ix + 1, iy), fade[..., 0])
        north = self._lerp(self._lattice(ix, iy + 1), self._lattice(ix + 1, iy + 1), fade[..., 0])
        return self._layer.amplitude * self._lerp(south, north, fade[..., 1])

    def _lattice(self, ix: Int64Array, iy: Int64Array) -> FloatArray:
        return self._hash.signed(ix if self._columns is None else ix % self._columns, iy)

    @staticmethod
    def _fade(fractions: FloatArray) -> FloatArray:
        return fractions * fractions * fractions * (fractions * (fractions * 6.0 - 15.0) + 10.0)

    @staticmethod
    def _lerp(start: FloatArray, end: FloatArray, weight: FloatArray) -> FloatArray:
        return start + weight * (end - start)
