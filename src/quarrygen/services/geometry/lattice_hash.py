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


class LatticeHash:
    def __init__(self, seed: int) -> None:
        self._seed_hash = np.uint64((seed * NOISE_HASH_SEED) & NOISE_UINT64_MASK)

    def unit(self, ix: Int64Array, iy: Int64Array) -> FloatArray:
        hashed = self._mix(
            (ix.view(np.uint64) * np.uint64(NOISE_HASH_X))
            ^ (iy.view(np.uint64) * np.uint64(NOISE_HASH_Y))
            ^ self._seed_hash,
        )
        return np.asarray((hashed >> np.uint64(NOISE_MANTISSA_SHIFT)).astype(np.float64) * NOISE_MANTISSA_SCALE)

    def signed(self, ix: Int64Array, iy: Int64Array) -> FloatArray:
        return 2.0 * self.unit(ix, iy) - 1.0

    @staticmethod
    def _mix(hashed: UInt64Array) -> UInt64Array:
        shift = np.uint64(NOISE_MIX_SHIFT)
        hashed = (hashed ^ (hashed >> shift)) * np.uint64(NOISE_MIX_FIRST)
        hashed = (hashed ^ (hashed >> shift)) * np.uint64(NOISE_MIX_SECOND)
        return hashed ^ (hashed >> shift)
