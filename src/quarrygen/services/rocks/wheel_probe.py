import math

import numpy as np

from quarrygen.constants import (
    GEOMETRY_EPSILON,
    WHEEL_PROBE_BATCH,
    WHEEL_PROBE_CLEARANCE,
    WHEEL_PROBE_HALF_WIDTH,
    WHEEL_PROBE_HEADINGS,
    WHEEL_PROBE_RADIUS,
    WHEEL_PROBE_STEP,
)
from quarrygen.services.geometry.arrays import BoolArray, FloatArray, Int64Array


class WheelProbe:
    def __init__(self, dirt: FloatArray, inside: BoolArray, spacing: float) -> None:
        self._offsets, self._lifts, self._starts = self._tread(dirt.shape[1], spacing)
        self.nodes = self._nodes(inside, spacing)
        self._numbers = np.full(dirt.shape, -1, dtype=np.int64)
        self._numbers.flat[self.nodes] = np.arange(len(self.nodes))
        self._reach = math.ceil(WHEEL_PROBE_RADIUS / spacing)
        self._dirt = np.empty((len(self.nodes), WHEEL_PROBE_HEADINGS))
        for start in range(0, len(self.nodes), WHEEL_PROBE_BATCH):
            batch = slice(start, start + WHEEL_PROBE_BATCH)
            self._dirt[batch] = self._contacts(dirt, self.nodes[batch])

    def gaps(self, rocks: FloatArray) -> BoolArray:
        gaps = np.empty(len(self.nodes), dtype=np.bool_)
        for start in range(0, len(self.nodes), WHEEL_PROBE_BATCH):
            numbers = np.arange(start, min(start + WHEEL_PROBE_BATCH, len(self.nodes)))
            gaps[numbers] = self.gaps_at(rocks, numbers)
        return gaps

    def gaps_at(self, rocks: FloatArray, numbers: Int64Array) -> BoolArray:
        reached = self._contacts(rocks, self.nodes[numbers]) > self._dirt[numbers] + WHEEL_PROBE_CLEARANCE
        return np.asarray(~reached.all(axis=1), dtype=np.bool_)

    def closing_height(self, number: int) -> float:
        return float(self._dirt[number].max()) + WHEEL_PROBE_CLEARANCE

    def near(self, rows: slice, columns: slice) -> Int64Array:
        numbers = self._numbers[
            max(rows.start - self._reach, 0) : rows.stop + self._reach,
            max(columns.start - self._reach, 0) : columns.stop + self._reach,
        ]
        return np.asarray(numbers[numbers >= 0], dtype=np.int64)

    def _contacts(self, surface: FloatArray, nodes: Int64Array) -> FloatArray:
        touching = surface.ravel()[nodes[:, np.newaxis] + self._offsets] + self._lifts
        return np.asarray(np.maximum.reduceat(touching, self._starts, axis=1), dtype=np.float64)

    @staticmethod
    def _nodes(inside: BoolArray, spacing: float) -> Int64Array:
        stride = max(1, round(WHEEL_PROBE_STEP / spacing))
        reach = math.ceil(WHEEL_PROBE_RADIUS / spacing)
        probed = np.zeros_like(inside)
        window = (slice(reach, inside.shape[0] - reach, stride), slice(reach, inside.shape[1] - reach, stride))
        probed[window] = inside[window]
        return np.asarray(np.flatnonzero(probed), dtype=np.int64)

    @staticmethod
    def _tread(columns: int, spacing: float) -> tuple[Int64Array, FloatArray, Int64Array]:
        reach = math.ceil(WHEEL_PROBE_RADIUS / spacing)
        steps = np.arange(-reach, reach + 1)
        column, row = np.meshgrid(steps, steps)
        offsets, lifts, starts = [], [], [0]
        for heading in range(WHEEL_PROBE_HEADINGS):
            angle = heading * math.pi / WHEEL_PROBE_HEADINGS
            along = (column * math.cos(angle) + row * math.sin(angle)) * spacing
            across = (row * math.cos(angle) - column * math.sin(angle)) * spacing
            touched = (np.abs(along) <= WHEEL_PROBE_RADIUS + GEOMETRY_EPSILON) & (
                np.abs(across) <= WHEEL_PROBE_HALF_WIDTH + GEOMETRY_EPSILON
            )
            drop = np.sqrt(np.maximum(WHEEL_PROBE_RADIUS**2 - along[touched] ** 2, 0.0)) - WHEEL_PROBE_RADIUS
            offsets.append((row * columns + column)[touched])
            lifts.append(drop)
            starts.append(starts[-1] + len(drop))
        return np.concatenate(offsets), np.concatenate(lifts), np.array(starts[:-1])
