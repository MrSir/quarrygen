import numpy as np

from quarrygen.constants import WALL_CAP_MIN_TURN
from quarrygen.services.geometry.arrays import FloatArray, Int64Array


class CapTriangulator:
    def __init__(self, front: FloatArray, back: FloatArray) -> None:
        self._places = np.concatenate([front, back])
        self._front_count = len(front)

    def triangles(self) -> Int64Array:
        order = np.lexsort((np.arange(len(self._places)), self._places[:, 0])).tolist()
        stack = order[:2]
        found: list[tuple[int, int, int]] = []
        for vertex in order[2:-1]:
            stack = self._advance(stack, vertex, found)
        found.extend(self._fan(stack, order[-1]))
        return np.array([self._wound(corners) for corners in found], dtype=np.int64)

    def _advance(self, stack: list[int], vertex: int, found: list[tuple[int, int, int]]) -> list[int]:
        if self._on_front(vertex) != self._on_front(stack[-1]):
            found.extend(self._fan(stack, vertex))
            return [stack[-1], vertex]
        kept = list(stack)
        while len(kept) > 1 and self._opens_inward(kept[-2], kept[-1], vertex):
            found.append((kept[-2], kept[-1], vertex))
            kept.pop()
        return [*kept, vertex]

    @staticmethod
    def _fan(stack: list[int], vertex: int) -> list[tuple[int, int, int]]:
        return [(first, second, vertex) for first, second in zip(stack[:-1], stack[1:], strict=True)]

    def _on_front(self, vertex: int) -> bool:
        return vertex < self._front_count

    def _opens_inward(self, first: int, second: int, third: int) -> bool:
        turn = self._turn(first, second, third)
        return (turn if self._on_front(third) else -turn) < -WALL_CAP_MIN_TURN

    def _wound(self, corners: tuple[int, int, int]) -> tuple[int, int, int]:
        first, second, third = corners
        return corners if self._turn(first, second, third) > 0.0 else (first, third, second)

    def _turn(self, first: int, second: int, third: int) -> float:
        start = self._places[first]
        across, beyond = self._places[second] - start, self._places[third] - start
        return float(across[0] * beyond[1] - across[1] * beyond[0])
