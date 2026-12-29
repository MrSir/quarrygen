import numpy as np

from quarrygen.constants import SAWN_SEED_OFFSET, WEATHERED_SEED_OFFSET
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import QuarryWalls
from quarrygen.services.walls.blasted_relief import blasted_relief, wall_swell
from quarrygen.services.walls.sawn_relief import SawnRelief
from quarrygen.services.walls.wall_relief import WallRelief
from quarrygen.services.walls.wall_styles import WallStyles
from quarrygen.services.walls.weathered_relief import WeatheredRelief


class StyledRelief:
    def __init__(self, styles: WallStyles, base: WallRelief, accents: tuple[WallRelief, ...]) -> None:
        self._styles = styles
        self._base = base
        self._accents = accents

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        weights = self._styles.weights(stations)
        depths = (1.0 - np.sum(weights, axis=-1)) * self._base.evaluate(stations, heights)
        for index, relief in enumerate(self._accents):
            if np.any(weights[..., index] > 0.0):
                depths = depths + weights[..., index] * relief.evaluate(stations, heights)
        return np.asarray(depths, dtype=np.float64)


class SwollenRelief:
    def __init__(self, swell: WallRelief, relief: WallRelief) -> None:
        self._swell = swell
        self._relief = relief

    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray:
        return self._swell.evaluate(stations, heights) + self._relief.evaluate(stations, heights)


def styled_relief(walls: QuarryWalls, line: FaceLine, face: int, styles: WallStyles) -> StyledRelief:
    seed, loop = walls.seed + face, line.length()
    sawn = SawnRelief(seed + SAWN_SEED_OFFSET, walls.sawn, walls.depth, line.lean(), loop)
    weathered = WeatheredRelief(seed + WEATHERED_SEED_OFFSET, walls.weathered, walls.depth, loop)
    return StyledRelief(
        styles,
        blasted_relief(seed, walls.blasted, walls.depth, loop),
        (sawn, SwollenRelief(wall_swell(seed, walls.blasted, walls.depth, loop), weathered)),
    )
