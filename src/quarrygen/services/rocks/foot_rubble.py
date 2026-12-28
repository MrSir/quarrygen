import random
from collections.abc import Iterator
from typing import Protocol

import numpy as np

from quarrygen.constants import ROCK_FOOT_DENSITY_SPREAD, ROCK_FOOT_REACH_SHARE, ROCK_FOOT_STREAM
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import FootRubble, Rocks
from quarrygen.services.rocks.rock_piles import RockDropper, RockPlacement
from quarrygen.services.walls.wall_runs import WallRun
from quarrygen.services.walls.wall_surface import WallFoot


class WallFeet(Protocol):
    def runs(self) -> tuple[tuple[int, WallRun], ...]: ...

    def foot(self, face: int, run: WallRun, stations: FloatArray) -> WallFoot: ...


class FootRubbleLayer:
    def __init__(self, rocks: Rocks, rubble: FootRubble, dropper: RockDropper, walls: WallFeet) -> None:
        self._seed = rocks.seed
        self._rubble = rubble
        self._pieces = tuple(piece for piece in rocks.pieces if piece.name in rubble.pieces)
        self._dropper = dropper
        self._walls = walls

    def place(self) -> Iterator[RockPlacement]:
        for number, (face, run) in enumerate(self._walls.runs()):
            generator = random.Random(f"{self._seed}:{ROCK_FOOT_STREAM}:{number}")
            yield from self._along(face, run, generator)

    def _along(self, face: int, run: WallRun, generator: random.Random) -> Iterator[RockPlacement]:
        stations = self._stations(run, generator)
        foot = self._walls.foot(face, run, stations)
        for point, outward in zip(foot.points, foot.outward, strict=True):
            piece = self._dropper.pick(generator, self._pieces)
            out = piece.size * ROCK_FOOT_REACH_SHARE + generator.triangular(0.0, self._rubble.depth, 0.0)
            placement = self._dropper.drop(piece, point + outward * out, generator)
            if placement is not None:
                yield placement

    def _stations(self, run: WallRun, generator: random.Random) -> FloatArray:
        count = max(1, round(run.length() / self._rubble.stretch))
        period = run.length() / count
        covered = self._rubble.coverage * period
        stations: list[float] = []
        for number in range(count):
            start = run.start + number * period + generator.uniform(0.0, period - covered)
            density = 1.0 + generator.uniform(-ROCK_FOOT_DENSITY_SPREAD, ROCK_FOOT_DENSITY_SPREAD)
            rocks = round(covered * self._rubble.rocks_per_metre * density)
            stations.extend(start + covered * (index + generator.random()) / rocks for index in range(rocks))
        return np.array(stations, dtype=np.float64)
