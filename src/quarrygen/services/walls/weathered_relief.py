import numpy as np

from quarrygen.constants import LUMP_OCTAVES
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import NoiseLayer
from quarrygen.services.layout.wall_layout import WeatheredWall
from quarrygen.services.walls.wall_noise import WallNoise


class WeatheredRelief:
    def __init__(self, seed: int, wall: WeatheredWall, depth: float, loop: float) -> None:
        self._lumps = tuple(
            (share * depth, WallNoise(NoiseLayer(seed + index, 1.0, wall.lump_size * size), loop))
            for index, (share, size) in enumerate(LUMP_OCTAVES)
        )

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        return np.asarray(
            sum(depth * (1.0 - 2.0 * np.abs(noise.evaluate(stations, heights))) for depth, noise in self._lumps),
            dtype=np.float64,
        )
