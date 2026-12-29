from typing import Protocol

from quarrygen.services.geometry.arrays import FloatArray


class WallRelief(Protocol):
    def evaluate(self, stations: FloatArray, heights: FloatArray) -> FloatArray: ...
