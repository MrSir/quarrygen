import numpy as np

from quarrygen.constants import (
    BED_GROOVE_WIDTH,
    BED_JITTER,
    BED_OFFSET_SHARE,
    BED_WARP_SHARE,
    BLOCK_LOSS_CHANCE,
    BLOCK_LOSS_SHARE,
    BLOCK_OFFSET_SHARE,
    BLOCK_TILT,
    CRACK_CHANCE,
    CRACK_DEPTH_SHARE,
    FACET_OFFSET_SHARE,
    FACET_TILT,
    ROUGHNESS_SHARE,
    ROUGHNESS_WAVELENGTH,
    SWELL_SHARE,
    SWELL_SIZE_RATIO,
)
from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.geometry.lattice_hash import LatticeHash
from quarrygen.services.layout.quarry_layout import NoiseLayer
from quarrygen.services.layout.wall_layout import BlastedWall
from quarrygen.services.walls.wall_noise import JitteredCells, WallNoise, whole_cells


class RockFacets:
    def __init__(self, seed: int, size: float, depth: float, loop: float) -> None:
        self._count = whole_cells(loop, size)
        self._width = loop / self._count
        self._size = size
        self._depth = depth
        self._across, self._up, self._offset, self._turn, self._tip = (LatticeHash(seed + index) for index in range(5))

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        column = np.floor(stations / self._width).astype(np.int64)
        row = np.floor(heights / self._size).astype(np.int64)
        nearest = np.full(stations.shape, np.inf)
        depths = np.zeros(stations.shape)
        for column_step in (-1, 0, 1):
            for row_step in (-1, 0, 1):
                distances, facet = self._facet(stations, heights, column + column_step, row + row_step)
                depths = np.where(distances < nearest, facet, depths)
                nearest = np.minimum(distances, nearest)
        return depths

    def _facet(
        self, stations: FloatArray, heights: FloatArray, column: Int64Array, row: Int64Array
    ) -> tuple[FloatArray, FloatArray]:
        wrapped = np.asarray(column % self._count, dtype=np.int64)
        across = stations - (column + self._across.unit(wrapped, row)) * self._width
        up = heights - (row + self._up.unit(wrapped, row)) * self._size
        tilt = self._turn.signed(wrapped, row) * across + self._tip.signed(wrapped, row) * up
        offset = self._depth * FACET_OFFSET_SHARE * self._offset.signed(wrapped, row)
        return across * across + up * up, np.asarray(offset + FACET_TILT * tilt, dtype=np.float64)


class BeddedBlocks:
    def __init__(self, seed: int, wall: BlastedWall, depth: float, loop: float) -> None:
        self._depth = depth
        warp = NoiseLayer(seed, wall.bed_height * BED_WARP_SHARE, wall.facet_size * SWELL_SIZE_RATIO)
        self._warp = WallNoise(warp, loop)
        self._beds = JitteredCells(seed + 1, wall.bed_height, BED_JITTER)
        self._joints = JitteredCells(seed + 2, wall.block_width, BED_JITTER, loop)
        self._bed_offset, self._offset, self._turn, self._loss, self._crack = (
            LatticeHash(seed + index) for index in range(3, 8)
        )

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        warped = heights + self._warp.evaluate(stations, heights)
        bed, bed_inset = self._beds.locate(warped, np.zeros(stations.shape, dtype=np.int64))
        block, joint_inset = self._joints.locate(stations, bed)
        fixed = np.zeros(stations.shape, dtype=np.int64)
        offset = BED_OFFSET_SHARE * self._bed_offset.signed(bed, fixed)
        offset += BLOCK_OFFSET_SHARE * self._offset.signed(block, bed)
        offset -= BLOCK_LOSS_SHARE * (self._loss.unit(block, bed) < BLOCK_LOSS_CHANCE)
        cracked = self._crack.unit(block, bed) < CRACK_CHANCE
        groove = np.maximum(self._groove(bed_inset), np.where(cracked, self._groove(joint_inset), 0.0))
        tilt = BLOCK_TILT * self._turn.signed(block, bed) * joint_inset
        return np.asarray(self._depth * (offset - CRACK_DEPTH_SHARE * groove) + tilt, dtype=np.float64)

    @staticmethod
    def _groove(inset: FloatArray) -> FloatArray:
        return np.asarray(np.clip(1.0 - inset / BED_GROOVE_WIDTH, 0.0, 1.0), dtype=np.float64)


class BlastedRelief:
    def __init__(self, swell: WallNoise, facets: RockFacets, blocks: BeddedBlocks, roughness: WallNoise) -> None:
        self._parts = (swell, facets, blocks, roughness)

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        return np.asarray(sum(part.evaluate(stations, heights) for part in self._parts), dtype=np.float64)


def wall_swell(seed: int, wall: BlastedWall, depth: float, loop: float) -> WallNoise:
    return WallNoise(NoiseLayer(seed, depth * SWELL_SHARE, wall.facet_size * SWELL_SIZE_RATIO), loop)


def blasted_relief(seed: int, wall: BlastedWall, depth: float, loop: float) -> BlastedRelief:
    return BlastedRelief(
        wall_swell(seed, wall, depth, loop),
        RockFacets(seed + 100, wall.facet_size, depth, loop),
        BeddedBlocks(seed + 200, wall, depth, loop),
        WallNoise(NoiseLayer(seed + 300, depth * ROUGHNESS_SHARE, ROUGHNESS_WAVELENGTH), loop),
    )
