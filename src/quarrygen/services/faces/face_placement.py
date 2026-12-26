import math
import random
from dataclasses import dataclass, replace

import numpy as np

from quarrygen.constants import (
    FACE_FOOTPRINT_SAMPLE_SPACING,
    FACE_MIN_SPAN_RATIO,
    FACE_WALL_BURIED,
    FACE_WALL_THICKNESS,
    GEOMETRY_EPSILON,
    HEIGHT_GRID_SPACING,
)
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import CutFaces


@dataclass(frozen=True)
class FacePlacement:
    piece: str
    x: float
    y: float
    z: float
    yaw_degrees: float
    pitch_degrees: float
    scale: tuple[float, float, float]


@dataclass(frozen=True)
class FaceWall:
    x: float
    y: float
    z: float
    yaw_degrees: float
    size: tuple[float, float, float]


@dataclass(frozen=True, eq=False)
class FaceFooting:
    base: FloatArray
    uphill: FloatArray
    run: float
    span: float
    shift: float
    share: float


@dataclass(frozen=True, eq=False)
class FaceSlot:
    centre: FloatArray
    inward: FloatArray
    along: FloatArray
    bottom: float
    rise: float
    run: float
    turn_degrees: float
    standoff: float


class BlockedGround:
    def __init__(self, mask: BoolArray, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._mask = mask
        self._spacing = spacing

    def depths(self, points: FloatArray) -> BoolArray:
        rows, columns = self._mask.shape
        indices = np.rint(points / self._spacing).astype(int)
        covered = self._mask[np.clip(indices[..., 1], 0, rows - 1), np.clip(indices[..., 0], 0, columns - 1)]
        return np.asarray(np.any(covered, axis=0), dtype=np.bool_)


class FacePiecePlacer:
    def __init__(self, faces: CutFaces, blocked: BlockedGround, ground: GridSampler) -> None:
        self._faces = faces
        self._blocked = blocked
        self._ground = ground

    def place(self, line: FaceLine, face: int) -> tuple[FacePlacement, ...]:
        generator = random.Random(f"{self._faces.seed}:{face}")
        return tuple(placement for span in self.line_spans(line) for placement in self.pieces(span, generator))

    def line_spans(self, line: FaceLine) -> tuple[FaceSlot, ...]:
        count = max(1, math.ceil(line.length() / (self._faces.piece_width - self._faces.overlap)))
        return tuple(
            span
            for number in range(count)
            for span in self.spans(self.slot(line, (number + 0.5) * line.length() / count))
            if span.rise > self._faces.tuck
        )

    def walls(self, line: FaceLine) -> tuple[FaceWall, ...]:
        if not self._faces.toe_wall_height:
            return ()
        return tuple(wall for span in self.line_spans(line) if (wall := self.wall(span)) is not None)

    def wall(self, slot: FaceSlot) -> FaceWall | None:
        if slot.standoff != self._faces.toe_standoff:
            return None
        footing = self.footing(slot)
        if footing is None or self.wall_blocked(slot):
            return None
        front = slot.standoff + self._faces.toe_wall_standoff
        centre = slot.centre + slot.along * footing.shift + slot.inward * (front - FACE_WALL_THICKNESS / 2.0)
        height = self._faces.toe_wall_height + FACE_WALL_BURIED
        return FaceWall(
            float(centre[0]),
            float(centre[1]),
            slot.bottom - FACE_WALL_BURIED + height / 2.0,
            math.degrees(math.atan2(slot.inward[1], slot.inward[0])),
            (FACE_WALL_THICKNESS, footing.share * self._faces.piece_width, height),
        )

    def wall_blocked(self, slot: FaceSlot) -> bool:
        face = slot.standoff + self._faces.toe_wall_standoff
        front = face + self._faces.clearance
        back = face - FACE_WALL_THICKNESS - self._faces.clearance
        depths = np.linspace(-front, -back, math.ceil((front - back) / FACE_FOOTPRINT_SAMPLE_SPACING) + 1)
        return bool(np.any(self._blocked.depths(self.footprint(slot, depths))))

    def slot(self, line: FaceLine, station: float) -> FaceSlot:
        half = self._faces.piece_width / 2.0
        start = line.at(line.toe, station - half)
        end = line.at(line.toe, station + half)
        middle = line.at(line.toe, station)
        along = (end - start) / max(float(np.linalg.norm(end - start)), GEOMETRY_EPSILON)
        inward = np.array([-along[1], along[0]])
        if np.dot(inward, line.at(line.inward, station)) < 0.0:
            inward = -inward
        bulge = max(float(np.dot((start + end) / 2.0 - middle, inward)), 0.0)
        centre = middle + inward * bulge
        bottom = float(line.at(line.toe_heights, station))
        return FaceSlot(
            centre,
            inward,
            along,
            bottom,
            float(line.at(line.lip_heights, station)) - bottom,
            max(float(np.dot(centre - line.at(line.lip, station), inward)), 0.0),
            self.turn_degrees(line.at(line.inward, station - half), line.at(line.inward, station + half), end - start),
            self._faces.toe_standoff,
        )

    @staticmethod
    def turn_degrees(start: FloatArray, end: FloatArray, chord: FloatArray) -> float:
        cosine = np.dot(start, end) / max(float(np.linalg.norm(start) * np.linalg.norm(end)), GEOMETRY_EPSILON)
        angle = math.degrees(math.acos(float(np.clip(cosine, -1.0, 1.0))))
        return -angle if np.dot(end - start, chord) < 0.0 else angle

    def piece_name(self, turn_degrees: float, generator: random.Random) -> str:
        straight = generator.choices(
            self._faces.straight_pieces, [piece.weight for piece in self._faces.straight_pieces]
        )[0].name
        if turn_degrees <= -self._faces.corner_threshold_degrees:
            return self._faces.in_corner_piece
        if turn_degrees >= self._faces.corner_threshold_degrees:
            return self._faces.out_corner_piece
        return straight

    def footing(self, slot: FaceSlot) -> FaceFooting | None:
        run = slot.run + slot.standoff - self._faces.lip_standoff
        length = math.hypot(run, slot.rise)
        if length <= GEOMETRY_EPSILON:
            return None
        uphill = np.array([*(-slot.inward * run), slot.rise]) / length
        base = np.array([*(slot.centre + slot.inward * slot.standoff), slot.bottom])
        base -= uphill * self._faces.sink
        span = length - self._faces.tuck + self._faces.sink
        shift, share = self.support(slot, base, uphill, span)
        if share < FACE_MIN_SPAN_RATIO:
            return None
        return FaceFooting(base, uphill, run, span, shift, share)

    def pieces(self, slot: FaceSlot, generator: random.Random) -> tuple[FacePlacement, ...]:
        footing = self.footing(slot)
        if footing is None:
            return ()
        run, uphill, span, share = footing.run, footing.uphill, footing.span, footing.share
        length = math.hypot(run, slot.rise)
        stack = max(1, round(span / self._faces.piece_height))
        base = footing.base + np.array([*(slot.along * footing.shift), 0.0])
        outward = np.array([*(slot.inward * slot.rise), run]) / length
        height = span / stack
        pitch = math.degrees(math.atan2(run, slot.rise))
        tucked = outward * self._faces.bottom_setback
        tucked_pitch = pitch - math.degrees(math.atan2(self._faces.bottom_setback, height))
        tucked_height = math.hypot(height, self._faces.bottom_setback)
        first = self.placement(slot, base, height, share, pitch, generator)
        return (
            first,
            *(
                self.placement(
                    slot, base + uphill * height * level - tucked, tucked_height, share, tucked_pitch, generator
                )
                for level in range(1, stack)
            ),
        )

    def support(self, slot: FaceSlot, base: FloatArray, uphill: FloatArray, span: float) -> tuple[float, float]:
        half = self._faces.piece_width / 2.0
        across = np.linspace(-half, half, math.ceil(2.0 * half / FACE_FOOTPRINT_SAMPLE_SPACING) + 1)
        reaches = np.linspace(0.0, span, math.ceil(span / FACE_FOOTPRINT_SAMPLE_SPACING) + 1)
        along = np.array([*slot.along, 0.0])
        points = base + across[:, np.newaxis, np.newaxis] * along + reaches[:, np.newaxis] * uphill
        held = np.max(points[..., 2] - self._ground.sample(points[..., :2]), axis=1) <= self._faces.max_hover
        edges = np.flatnonzero(np.diff(np.concatenate(([False], held, [False])).astype(np.int8)))
        if not len(edges):
            return 0.0, 0.0
        first, past = max(zip(edges[::2], edges[1::2], strict=True), key=lambda run: run[1] - run[0])
        low, high = float(across[first]), float(across[past - 1])
        return (low + high) / 2.0, (high - low) / self._faces.piece_width

    def placement(
        self, slot: FaceSlot, base: FloatArray, height: float, share: float, pitch: float, generator: random.Random
    ) -> FacePlacement:
        jitter = self._faces.scale_jitter
        return FacePlacement(
            self.piece_name(slot.turn_degrees, generator),
            float(base[0]),
            float(base[1]),
            float(base[2]),
            math.degrees(math.atan2(slot.inward[1], slot.inward[0]))
            + generator.uniform(-self._faces.yaw_jitter_degrees, self._faces.yaw_jitter_degrees),
            pitch + generator.uniform(-self._faces.lean_jitter_degrees, self._faces.lean_jitter_degrees),
            (
                share * (1.0 + generator.uniform(-jitter, jitter)),
                1.0 + generator.uniform(-jitter, jitter),
                height / self._faces.piece_height,
            ),
        )

    def spans(self, slot: FaceSlot) -> tuple[FaceSlot, ...]:
        depths = self.depths(slot)
        blocked = self._blocked.depths(self.footprint(slot, depths))
        if not np.any(blocked):
            return (slot,)
        near = np.abs(depths[:, np.newaxis] - depths[blocked]) <= self._faces.clearance
        clear = ~np.any(near, axis=1) & (depths >= 0.0) & (depths <= slot.run)
        edges = np.flatnonzero(np.diff(np.concatenate(([False], clear, [False])).astype(np.int8)))
        return tuple(
            span
            for first, past in zip(edges[::2], edges[1::2], strict=True)
            if (span := self.span(slot, float(depths[first]), float(depths[past - 1]))).rise
            >= self._faces.piece_height * FACE_MIN_SPAN_RATIO
        )

    def span(self, slot: FaceSlot, low: float, high: float) -> FaceSlot:
        bottom = self.height(slot, low)
        return replace(
            slot,
            centre=slot.centre - slot.inward * low,
            bottom=bottom,
            rise=self.height(slot, high) - bottom,
            run=high - low,
            standoff=slot.standoff if low < FACE_FOOTPRINT_SAMPLE_SPACING else -self._faces.bottom_setback,
        )

    def height(self, slot: FaceSlot, depth: float) -> float:
        if depth < FACE_FOOTPRINT_SAMPLE_SPACING:
            return slot.bottom
        if depth > slot.run - FACE_FOOTPRINT_SAMPLE_SPACING:
            return slot.bottom + slot.rise
        return float(self._ground.sample(slot.centre - slot.inward * depth))

    def depths(self, slot: FaceSlot) -> FloatArray:
        front = self._faces.toe_standoff + self._faces.clearance
        back = slot.run + self._faces.clearance
        return np.linspace(-front, back, math.ceil((front + back) / FACE_FOOTPRINT_SAMPLE_SPACING) + 1)

    def footprint(self, slot: FaceSlot, depths: FloatArray) -> FloatArray:
        reach = self._faces.piece_width / 2.0 + self._faces.clearance
        across = np.linspace(-reach, reach, math.ceil(2.0 * reach / FACE_FOOTPRINT_SAMPLE_SPACING) + 1)
        return np.asarray(
            slot.centre + across[:, np.newaxis, np.newaxis] * slot.along - depths[:, np.newaxis] * slot.inward,
            dtype=np.float64,
        )
