import numpy as np

from quarrygen.constants import (
    BED_JITTER,
    CREST_BREAK_SEED_OFFSET,
    CREST_CHIP_DROP_SHARE,
    CREST_CHIP_WIDTH_SHARE,
    CREST_LOSS_CHANCE,
)
from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.geometry.lattice_hash import LatticeHash
from quarrygen.services.walls.wall_noise import JitteredCells


class BrokenCrest:
    def __init__(self, seed: int, drop: float, block_width: float, loop: float) -> None:
        self._drop = drop
        first = seed + CREST_BREAK_SEED_OFFSET
        self._blocks = JitteredCells(first, block_width, BED_JITTER, loop)
        self._chips = JitteredCells(first + 1, block_width * CREST_CHIP_WIDTH_SHARE, BED_JITTER, loop)
        self._loss, self._depth, self._chip = (LatticeHash(first + index) for index in range(2, 5))

    def drops(self, stations: FloatArray) -> FloatArray:
        row = np.zeros(stations.shape, dtype=np.int64)
        block, chip = self._blocks.locate(stations, row)[0], self._chips.locate(stations, row)[0]
        share = (1.0 - CREST_CHIP_DROP_SHARE) * self._lost(block, row) + CREST_CHIP_DROP_SHARE * self._chip.unit(
            chip, row
        )
        return np.asarray(self._drop * share, dtype=np.float64)

    def _lost(self, block: Int64Array, row: Int64Array) -> FloatArray:
        return np.where(self._loss.unit(block, row) < CREST_LOSS_CHANCE, self._depth.unit(block, row), 0.0)
