import numpy as np

from quarrygen.constants import LOWER_FACE_INDEX
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray, IndexArray
from quarrygen.services.roads.normal_lines import NormalLines
from quarrygen.services.roads.ramp_bench import Bench
from quarrygen.services.roads.road import Road, SetHeights
from tests.constants.layout import CIRCLE_CENTRE, CIRCLE_RADIUS
from tests.constants.roads import (
    BENCH_FACE_RISE,
    BENCH_FACE_SLOPE,
    BENCH_FACE_TOE,
    BENCH_RAMP_ANGLES,
    BENCH_RAMP_DEPTH,
    BENCH_RAMP_WIDTH,
    BENCH_VERTEX_COUNT,
    ROAD_SURFACES,
)


def circle_points(angles_degrees: FloatArray, depth: float = 0.0) -> FloatArray:
    angles = np.radians(angles_degrees)
    radius = CIRCLE_RADIUS - depth
    return np.asarray(np.asarray(CIRCLE_CENTRE) + radius * np.column_stack((np.cos(angles), np.sin(angles))))


def ring_angles() -> FloatArray:
    return np.asarray(np.linspace(0.0, 360.0, BENCH_VERTEX_COUNT + 1)[:-1], dtype=np.float64)


def circle_lines() -> NormalLines:
    ring = circle_points(ring_angles())
    return NormalLines(np.vstack([ring, ring[:1]]))


def bare_face() -> FaceLine:
    lines = circle_lines()
    ring: IndexArray = lines.ring()
    toe_offsets = np.full(len(ring), BENCH_FACE_TOE)
    toe = lines.points(ring, toe_offsets)
    return FaceLine(
        toe,
        lines.points(ring, toe_offsets - BENCH_FACE_RISE / BENCH_FACE_SLOPE),
        lines.points(ring, toe_offsets + 1.0) - toe,
        np.zeros(len(ring)),
        np.full(len(ring), BENCH_FACE_RISE),
    )


def ramp_bench(clockwise: bool = False, depth: float = BENCH_RAMP_DEPTH) -> Bench:
    angles = np.linspace(*BENCH_RAMP_ANGLES, 241)
    centreline = circle_points(angles[::-1] if clockwise else angles, depth)
    heights = np.linspace(BENCH_FACE_RISE, 0.0, len(centreline))
    road = Road("bench", ROAD_SURFACES[0], centreline, BENCH_RAMP_WIDTH, SetHeights(heights), BENCH_FACE_SLOPE)
    return Bench(road, LOWER_FACE_INDEX, clockwise)


def depths(points: FloatArray) -> FloatArray:
    return np.asarray(CIRCLE_RADIUS - np.linalg.norm(points - np.asarray(CIRCLE_CENTRE), axis=-1), dtype=np.float64)


def angles_of(points: FloatArray) -> FloatArray:
    offsets = points - np.asarray(CIRCLE_CENTRE)
    return np.asarray(np.degrees(np.arctan2(offsets[..., 1], offsets[..., 0])), dtype=np.float64)
