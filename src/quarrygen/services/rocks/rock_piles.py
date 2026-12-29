import math
import random
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    GEOMETRY_EPSILON,
    ROCK_FLOOR_ATTEMPTS,
    ROCK_FLOOR_STREAM,
    ROCK_HEAP_STREAM,
    ROCK_TOE_STREAM,
)
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import RockPiece, RockRange, Rocks, SpoilHeap
from quarrygen.services.rocks.rock_ground import RockGround
from quarrygen.services.rocks.rock_spacing import RockSpacing
from quarrygen.services.selection.weighted_pick import pick_weighted


@dataclass(frozen=True)
class RockPlacement:
    piece: str
    x: float
    y: float
    z: float
    yaw_degrees: float
    pitch_degrees: float
    roll_degrees: float
    scale: float


def largest_rock(rocks: Rocks) -> float:
    return max(piece.size for piece in rocks.pieces) * (1.0 + rocks.scale_jitter)


class RockDropper:
    def __init__(self, rocks: Rocks, ground: RockGround) -> None:
        self._rocks = rocks
        self._ground = ground
        self._spacing = RockSpacing(largest_rock(rocks))

    def pick(self, generator: random.Random, pieces: tuple[RockPiece, ...] | None = None) -> RockPiece:
        return pick_weighted(generator, pieces or self._rocks.pieces)

    def drop_largest_first(
        self, rocks: Iterable[tuple[RockPiece, FloatArray]], generator: random.Random
    ) -> Iterator[RockPlacement]:
        for piece, point in sorted(rocks, key=lambda rock: -rock[0].size):
            placement = self.drop(piece, point, generator)
            if placement is not None:
                yield placement

    def drop(self, piece: RockPiece, point: FloatArray, generator: random.Random) -> RockPlacement | None:
        scale = 1.0 + generator.uniform(-self._rocks.scale_jitter, self._rocks.scale_jitter)
        yaw = generator.uniform(0.0, 360.0)
        pitch = generator.uniform(-self._rocks.tilt_degrees, self._rocks.tilt_degrees)
        roll = generator.uniform(-self._rocks.tilt_degrees, self._rocks.tilt_degrees)
        size = piece.size * scale
        if not self._spacing.allows(point, size) or not self._ground.allows(point, size):
            return None
        self._spacing.add(point, size)
        height = self._ground.height(point, size) - self._rocks.sink * size
        return RockPlacement(piece.name, float(point[0]), float(point[1]), height, yaw, pitch, roll, scale)


class RockPiles:
    def __init__(self, rocks: Rocks, dropper: RockDropper) -> None:
        self._rocks = rocks
        self._dropper = dropper

    def toe(self, lines: tuple[FaceLine, ...]) -> Iterator[RockPlacement]:
        piles = self._rocks.toe_piles
        pieces = tuple(piece for piece in self._rocks.pieces if piece.name in piles.pieces)
        for face, line in enumerate(lines):
            generator = self._stream(f"{ROCK_TOE_STREAM}:{face}")
            count = math.floor(line.length() / piles.spacing)
            for number in range(count):
                station = (number + generator.random()) * line.length() / count
                yield from self._pile(
                    piles.rocks, generator, lambda piece: self._at_toe(line, station, piece, generator), pieces
                )

    def heaps(self, heaps: tuple[SpoilHeap, ...]) -> Iterator[RockPlacement]:
        piles = self._rocks.heap_piles
        for heap in heaps:
            generator = self._stream(f"{ROCK_HEAP_STREAM}:{heap.name}")
            foot = heap.top_radius + heap.height / heap.slope
            for number in range(piles.piles):
                angle = (number + generator.random()) * 2.0 * math.pi / piles.piles
                centre = np.array(heap.centre) + foot * np.array([math.cos(angle), math.sin(angle)])
                yield from self._pile(piles.rocks, generator, lambda _: self._around(centre, piles.radius, generator))

    def floor(
        self, low: FloatArray, high: FloatArray, on_floor: Callable[[FloatArray], bool]
    ) -> Iterator[RockPlacement]:
        generator = self._stream(ROCK_FLOOR_STREAM)
        placed = 0
        for _ in range(self._rocks.floor_rocks * ROCK_FLOOR_ATTEMPTS):
            if placed == self._rocks.floor_rocks:
                return
            point = np.array([generator.uniform(low[0], high[0]), generator.uniform(low[1], high[1])])
            if not on_floor(point):
                continue
            placement = self._dropper.drop(self._dropper.pick(generator), point, generator)
            if placement is not None:
                placed += 1
                yield placement

    def _stream(self, name: str) -> random.Random:
        return random.Random(f"{self._rocks.seed}:{name}")

    def _pile(
        self,
        rocks: RockRange,
        generator: random.Random,
        point: Callable[[RockPiece], FloatArray],
        pieces: tuple[RockPiece, ...] | None = None,
    ) -> Iterator[RockPlacement]:
        picked = [self._dropper.pick(generator, pieces) for _ in range(generator.randint(rocks.lowest, rocks.highest))]
        yield from self._dropper.drop_largest_first([(piece, point(piece)) for piece in picked], generator)

    def _at_toe(self, line: FaceLine, station: float, piece: RockPiece, generator: random.Random) -> FloatArray:
        piles = self._rocks.toe_piles
        along = station + generator.uniform(-piles.length / 2.0, piles.length / 2.0)
        inward = line.at(line.inward, along)
        out = piles.standoff + piece.size / 2.0 + generator.triangular(0.0, piles.depth, 0.0)
        return line.at(line.toe, along) + inward / max(float(np.linalg.norm(inward)), GEOMETRY_EPSILON) * out

    @staticmethod
    def _around(centre: FloatArray, radius: float, generator: random.Random) -> FloatArray:
        reach = radius * math.sqrt(generator.random())
        angle = generator.uniform(0.0, 2.0 * math.pi)
        return np.asarray(centre + reach * np.array([math.cos(angle), math.sin(angle)]), dtype=np.float64)
