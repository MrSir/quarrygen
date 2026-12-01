import numpy as np

from quarrygen.constants import (
    NOISE_HASH_SEED,
    NOISE_HASH_X,
    NOISE_HASH_Y,
    NOISE_MANTISSA_SCALE,
    NOISE_MANTISSA_SHIFT,
    NOISE_MIX_FIRST,
    NOISE_MIX_SECOND,
    NOISE_MIX_SHIFT,
    NOISE_UINT64_MASK,
)
from quarrygen.services.geometry.arrays import FloatArray, Int64Array, UInt64Array
from quarrygen.services.layout.quarry_layout import NoiseLayer


class ValueNoise2D:
    def __init__(self, layer: NoiseLayer) -> None:
        self._layer = layer
        self._seed_hash = np.uint64((layer.seed * NOISE_HASH_SEED) & NOISE_UINT64_MASK)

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
        hashed = self._mix(
            (ix.view(np.uint64) * np.uint64(NOISE_HASH_X))
            ^ (iy.view(np.uint64) * np.uint64(NOISE_HASH_Y))
            ^ self._seed_hash,
        )
        unit = (hashed >> np.uint64(NOISE_MANTISSA_SHIFT)).astype(np.float64) * NOISE_MANTISSA_SCALE
        return 2.0 * unit - 1.0

    @staticmethod
    def _mix(hashed: UInt64Array) -> UInt64Array:
        shift = np.uint64(NOISE_MIX_SHIFT)
        hashed = (hashed ^ (hashed >> shift)) * np.uint64(NOISE_MIX_FIRST)
        hashed = (hashed ^ (hashed >> shift)) * np.uint64(NOISE_MIX_SECOND)
        return hashed ^ (hashed >> shift)

    @staticmethod
    def _fade(fractions: FloatArray) -> FloatArray:
        return fractions * fractions * fractions * (fractions * (fractions * 6.0 - 15.0) + 10.0)

    @staticmethod
    def _lerp(start: FloatArray, end: FloatArray, weight: FloatArray) -> FloatArray:
        return start + weight * (end - start)
