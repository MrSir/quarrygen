import dataclasses

import numpy as np
import pytest

from quarrygen.services.faces.bench_edges import BenchEdgeFinder, BenchEdges
from tests.bench_circle import circle_lines, ramp_bench, ring_angles
from tests.constants.roads import (
    BENCH_CROSSING_TOLERANCE,
    BENCH_FACE_RISE,
    BENCH_MIDDLE_TOLERANCE,
    BENCH_RAMP_ANGLES,
    BENCH_RAMP_DEPTH,
    BENCH_RAMP_WIDTH,
)

SIGNED_ANGLES = (ring_angles() + 180.0) % 360.0 - 180.0
BESIDE = (SIGNED_ANGLES >= BENCH_RAMP_ANGLES[0]) & (SIGNED_ANGLES <= BENCH_RAMP_ANGLES[1])


def edges(clockwise: bool = False, width: float = BENCH_RAMP_WIDTH) -> BenchEdges:
    road = dataclasses.replace(ramp_bench(clockwise).road, width=width)
    return BenchEdgeFinder(circle_lines()).find(road)


def test_find_marks_the_lines_beside_the_road_and_none_far_from_it() -> None:
    crossed = edges().crossed

    assert bool(np.all(crossed[BESIDE])) is True
    assert bool(np.any(crossed[np.abs(SIGNED_ANGLES) > BENCH_RAMP_ANGLES[1] + 4.0])) is False


@pytest.mark.parametrize("clockwise", [False, True])
@pytest.mark.parametrize("width", [2.0, BENCH_RAMP_WIDTH, 15.0])
def test_find_gives_the_two_sides_of_the_road(width: float, clockwise: bool) -> None:
    found = edges(clockwise, width)

    np.testing.assert_allclose(
        BENCH_RAMP_DEPTH - width / 2.0, found.wall_offsets[BESIDE], atol=BENCH_CROSSING_TOLERANCE
    )
    np.testing.assert_allclose(
        BENCH_RAMP_DEPTH + width / 2.0, found.open_offsets[BESIDE], atol=BENCH_CROSSING_TOLERANCE
    )


@pytest.mark.parametrize("clockwise", [False, True])
def test_find_gives_the_road_height_at_both_sides(clockwise: bool) -> None:
    found = edges(clockwise)
    low, high = BENCH_RAMP_ANGLES
    travelled = (high - SIGNED_ANGLES if clockwise else SIGNED_ANGLES - low) / (high - low)
    expected = (BENCH_FACE_RISE * (1.0 - travelled))[BESIDE]

    np.testing.assert_allclose(expected, found.wall_heights[BESIDE], atol=BENCH_MIDDLE_TOLERANCE)
    np.testing.assert_allclose(expected, found.open_heights[BESIDE], atol=BENCH_MIDDLE_TOLERANCE)
