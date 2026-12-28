import numpy as np

from quarrygen.constants import SAWN_JOINT_JITTER, SAWN_OFFSETS
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.lattice_hash import LatticeHash
from quarrygen.services.layout.quarry_layout import SawnWall
from quarrygen.services.walls.wall_noise import JitteredCells


class SawnRelief:
    def __init__(self, seed: int, wall: SawnWall, depth: float, lean: float, loop: float) -> None:
        self._wall = wall
        self._depth = depth
        self._lean = lean
        self._joints = JitteredCells(seed, wall.block_width, SAWN_JOINT_JITTER, loop)
        self._pick = LatticeHash(seed + 1)

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        steps = np.floor(heights / self._wall.step_height).astype(np.int64)
        block, _ = self._joints.locate(stations, steps)
        picked = np.floor(self._pick.unit(block, steps) * len(SAWN_OFFSETS)).astype(np.int64)
        upright = self._lean * (heights - (steps + 0.5) * self._wall.step_height)
        return np.asarray(self._depth * np.array(SAWN_OFFSETS)[picked] + upright, dtype=np.float64)
