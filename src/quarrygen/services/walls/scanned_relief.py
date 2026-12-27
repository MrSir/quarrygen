import numpy as np

from quarrygen.constants import SCAN_PATCH_OVERLAP, SCAN_PATCH_SHARPNESS
from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.lattice_hash import LatticeHash
from quarrygen.services.walls.relief_map import ReliefMap
from quarrygen.services.walls.wall_noise import whole_cells
from quarrygen.services.walls.wall_relief import WallRelief


class ScanPatches:
    def __init__(self, seed: int, maps: tuple[ReliefMap, ...], patch_size: float, loop: float) -> None:
        self._maps = maps
        self._samplers = tuple(GridSampler(relief.depths, relief.spacing) for relief in maps)
        self._count = whole_cells(loop, patch_size)
        self._width = loop / self._count
        self._height = patch_size
        self._pick, self._across, self._up, self._mirror = (LatticeHash(seed + index) for index in range(4))

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        column = np.floor(stations / self._width).astype(np.int64)
        row = np.floor(heights / self._height).astype(np.int64)
        total = np.zeros(stations.shape)
        weights = np.zeros(stations.shape)
        for column_step in (-1, 0, 1):
            for row_step in (-1, 0, 1):
                across = stations / self._width - (column + column_step) - 0.5
                up = heights / self._height - (row + row_step) - 0.5
                weight = self._weight(across) * self._weight(up)
                depths = self._patch(across, up, (column + column_step) % self._count, row + row_step)
                total += weight * depths
                weights += weight
        return np.asarray(total / weights, dtype=np.float64)

    @staticmethod
    def _weight(offsets: FloatArray) -> FloatArray:
        reach = 0.5 + SCAN_PATCH_OVERLAP
        return np.asarray(
            np.clip((reach - np.abs(offsets)) / SCAN_PATCH_OVERLAP / 2.0, 0.0, 1.0) ** SCAN_PATCH_SHARPNESS,
            dtype=np.float64,
        )

    def _patch(self, across: FloatArray, up: FloatArray, column: Int64Array, row: Int64Array) -> FloatArray:
        picked = np.floor(self._pick.unit(column, row) * len(self._maps)).astype(np.int64)
        turned = np.where(self._mirror.unit(column, row) < 0.5, -across, across)
        depths = np.zeros(across.shape)
        for index, (relief, sampler) in enumerate(zip(self._maps, self._samplers, strict=True)):
            x = self._window(turned * self._width, self._width, relief.width, self._across.unit(column, row))
            y = self._window(up * self._height, self._height, relief.height, self._up.unit(column, row))
            depths = np.where(picked == index, sampler.sample(np.stack([x, y], axis=-1)), depths)
        return depths

    @staticmethod
    def _window(offsets: FloatArray, size: float, extent: float, share: FloatArray) -> FloatArray:
        half = size * (0.5 + SCAN_PATCH_OVERLAP)
        spare = max(extent - 2.0 * half, 0.0)
        folded = np.abs(offsets + half + share * spare) % (2.0 * extent)
        return np.asarray(extent - np.abs(folded - extent), dtype=np.float64)


class ScannedRelief:
    def __init__(self, swell: WallRelief, patches: ScanPatches) -> None:
        self._swell = swell
        self._patches = patches

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        return self._swell.evaluate(stations, heights) + self._patches.evaluate(stations, heights)
