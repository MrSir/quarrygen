import math
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler


@dataclass(frozen=True)
class Anchor:
    name: str
    x: float
    y: float
    z: float
    yaw_degrees: float


def heading_degrees(start: FloatArray, end: FloatArray) -> float:
    return math.degrees(math.atan2(float(end[1] - start[1]), float(end[0] - start[0])))


class AnchorPlacer:
    def __init__(self, heights: FloatArray, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._sampler = GridSampler(heights, spacing)
        self._spacing = spacing

    def place(self, name: str, position: FloatArray, yaw_degrees: float) -> Anchor:
        return Anchor(
            name,
            float(position[0]),
            float(position[1]),
            float(self._sampler.sample(np.asarray(position, dtype=np.float64)[np.newaxis, :])[0]),
            yaw_degrees,
        )

    def slope(self, position: FloatArray) -> float:
        steps = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0], [0.0, -1.0]]) * self._spacing
        east, west, north, south = self._sampler.sample(np.asarray(position, dtype=np.float64) + steps)
        return math.hypot(east - west, north - south) / (2.0 * self._spacing)

    def chain(self, names: tuple[str, ...], positions: FloatArray) -> tuple[Anchor, ...]:
        headings = [heading_degrees(positions[index], positions[index + 1]) for index in range(len(positions) - 1)]
        yaws = [*headings, headings[-1]] if headings else [0.0]
        return tuple(self.place(name, position, yaw) for name, position, yaw in zip(names, positions, yaws))
