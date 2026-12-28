import math
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    HEIGHT_GRID_SPACING,
    LAYOUT_FACE_NAMES,
    WALL_FOOTPRINT_SHARES,
    WALL_LIP_SETBACK,
    WALL_MAX_LIP_CUT,
    WALL_MIN_HEIGHT,
    WALL_STATION_SPACING,
)
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import QuarryWalls


@dataclass(frozen=True)
class WallRun:
    start: float
    end: float
    closed: bool = False

    def length(self) -> float:
        return self.end - self.start

    def fade(self, stations: FloatArray, taper: float) -> FloatArray:
        if self.closed:
            return np.ones(stations.shape)
        inset = np.minimum(stations - self.start, self.end - stations)
        if taper <= 0.0:
            return np.where(inset > 0.0, 1.0, 0.0)
        return np.asarray(1.0 - cosine_falloff(np.maximum(inset, 0.0) / taper), dtype=np.float64)


@dataclass(frozen=True)
class WallSpan:
    name: str
    face: int
    run: WallRun
    start: float
    end: float


class WallGround:
    def __init__(self, open_ground: BoolArray, heights: FloatArray, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._open_ground = open_ground
        self._sampler = GridSampler(heights, spacing)
        self._spacing = spacing

    def is_open(self, points: FloatArray) -> BoolArray:
        rows, columns = self._open_ground.shape
        cells = np.rint(points / self._spacing).astype(np.int64)
        return self._open_ground[np.clip(cells[..., 1], 0, rows - 1), np.clip(cells[..., 0], 0, columns - 1)]

    def heights(self, points: FloatArray) -> FloatArray:
        return self._sampler.sample(points)


class WallPlanner:
    def __init__(self, walls: QuarryWalls, ground: WallGround) -> None:
        self._walls = walls
        self._ground = ground

    def spans(self, line: FaceLine, face: int) -> Iterator[WallSpan]:
        face_name = next(name for name, index in LAYOUT_FACE_NAMES.items() if index == face)
        number = 0
        for run in self.runs(line):
            count = max(1, round(run.length() / self._walls.section_length))
            edges = np.linspace(run.start, run.end, count + 1)
            for start, end in zip(edges[:-1], edges[1:], strict=True):
                number += 1
                yield WallSpan(f"{face_name.capitalize()}{number:02d}", face, run, float(start), float(end))

    def runs(self, line: FaceLine) -> tuple[WallRun, ...]:
        length = line.length()
        count = max(1, math.ceil(length / WALL_STATION_SPACING))
        step = length / count
        blocked = self._widened(
            self.blocked(line, np.arange(count, dtype=np.float64) * step), math.ceil(self._walls.clearance / step)
        )
        if not np.any(blocked):
            return (WallRun(0.0, length, True),)
        first = int(np.argmax(blocked))
        free = ~np.roll(blocked, -first)
        edges = np.flatnonzero(np.diff(np.concatenate(([False], free, [False])).astype(np.int8)))
        runs = (
            WallRun((first + int(start)) * step, (first + int(past) - 1) * step)
            for start, past in zip(edges[::2], edges[1::2], strict=True)
        )
        return tuple(run for run in runs if run.length() >= self._shortest())

    def blocked(self, line: FaceLine, stations: FloatArray) -> BoolArray:
        toe, lip = line.along(line.toe, stations), line.along(line.lip, stations)
        inward = line.along(line.inward, stations)
        inward = inward / np.linalg.norm(inward, axis=-1, keepdims=True)
        shares = np.array(WALL_FOOTPRINT_SHARES)[:, np.newaxis, np.newaxis]
        face = toe + shares * (lip - toe)
        reach = self._walls.stand_off + 2.0 * self._walls.depth
        offsets = np.linspace(0.0, reach, max(2, math.ceil(reach / WALL_STATION_SPACING) + 1))
        footprint = face + offsets[:, np.newaxis, np.newaxis, np.newaxis] * inward
        crossed = np.any(self._ground.is_open(footprint), axis=(0, 1))
        behind = self._ground.heights(lip - WALL_LIP_SETBACK * inward)
        lip_heights = line.along(line.lip_heights, stations)
        low = lip_heights - line.along(line.toe_heights, stations) < WALL_MIN_HEIGHT
        return np.asarray(crossed | low | (lip_heights - behind > WALL_MAX_LIP_CUT))

    def _shortest(self) -> float:
        return max(2.0 * self._walls.end_taper, WALL_STATION_SPACING)

    @staticmethod
    def _widened(blocked: BoolArray, steps: int) -> BoolArray:
        reach = min(steps, len(blocked))
        return np.any(np.stack([np.roll(blocked, step) for step in range(-reach, reach + 1)]), axis=0)
