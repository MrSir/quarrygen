import dataclasses

import numpy as np
import pytest

from quarrygen.constants import BENCH_WALL_MARGIN, WALL_MIN_HEIGHT
from quarrygen.services.faces.bench_edges import BenchEdgeFinder
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.faces.ramp_face_lines import RampFaceLines
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.roads.ramp_bench import Bench
from tests.bench_circle import angles_of, bare_face, circle_lines, circle_points, depths, ramp_bench
from tests.constants.roads import (
    BENCH_FACE_RISE,
    BENCH_FACE_SLOPE,
    BENCH_FACE_TOE,
    BENCH_MIDDLE_TOLERANCE,
    BENCH_RAMP_ANGLES,
    BENCH_RAMP_DEPTH,
    BENCH_RAMP_WIDTH,
    BENCH_VERTEX_COUNT,
)

HALF_WIDTH = BENCH_RAMP_WIDTH / 2.0
INNER = 4.0


def ramp_lines() -> RampFaceLines:
    lines = circle_lines()
    return RampFaceLines(lines, BenchEdgeFinder(lines), BENCH_FACE_SLOPE, BENCH_FACE_SLOPE)


def beside_the_ramp(points: FloatArray) -> BoolArray:
    angles = angles_of(points)
    return np.asarray((angles > BENCH_RAMP_ANGLES[0] + INNER) & (angles < BENCH_RAMP_ANGLES[1] - INNER))


def passes(line: FaceLine) -> tuple[BoolArray, BoolArray]:
    first = np.arange(len(line.toe)) < BENCH_VERTEX_COUNT
    beside = beside_the_ramp(line.toe)
    return beside & first, beside & ~first


@pytest.mark.parametrize("clockwise", [False, True])
def test_spiral_passes_the_ramp_first_as_the_cut_wall_and_last_as_the_wall_under_it(clockwise: bool) -> None:
    line = ramp_lines().spiral(bare_face(), ramp_bench(clockwise))
    cut, under = passes(line)

    np.testing.assert_allclose(
        BENCH_RAMP_DEPTH - HALF_WIDTH + BENCH_WALL_MARGIN, depths(line.toe)[cut], atol=BENCH_MIDDLE_TOLERANCE
    )
    np.testing.assert_allclose(
        BENCH_RAMP_DEPTH + HALF_WIDTH + BENCH_WALL_MARGIN, depths(line.lip)[under], atol=BENCH_MIDDLE_TOLERANCE
    )
    np.testing.assert_allclose(BENCH_FACE_RISE, line.lip_heights[cut], atol=BENCH_MIDDLE_TOLERANCE)
    np.testing.assert_allclose(0.0, line.toe_heights[under], atol=BENCH_MIDDLE_TOLERANCE)
    assert bool(np.sum(cut) > 200 and np.sum(under) > 200) is True


@pytest.mark.parametrize("clockwise", [False, True])
def test_spiral_shares_the_height_of_the_face_between_its_two_passes(clockwise: bool) -> None:
    line = ramp_lines().spiral(bare_face(), ramp_bench(clockwise))
    cut, under = passes(line)
    angles = angles_of(line.toe)
    order = np.argsort(angles[cut])
    beside = np.interp(angles[under], angles[cut][order], line.toe_heights[cut][order])

    np.testing.assert_allclose(beside, line.lip_heights[under], atol=BENCH_MIDDLE_TOLERANCE)
    down = np.diff(line.toe_heights[cut])
    assert bool(np.all(down < 0.0)) is True


@pytest.mark.parametrize("clockwise", [False, True])
def test_spiral_is_the_bare_face_away_from_the_ramp_and_one_line_without_jumps(clockwise: bool) -> None:
    line = ramp_lines().spiral(bare_face(), ramp_bench(clockwise))
    away = np.abs(angles_of(line.toe)) > BENCH_RAMP_ANGLES[1] + 2.0 * INNER

    np.testing.assert_allclose(BENCH_FACE_TOE, depths(line.toe)[away], atol=BENCH_MIDDLE_TOLERANCE)
    np.testing.assert_allclose(BENCH_FACE_RISE, (line.lip_heights - line.toe_heights)[away], atol=1e-9)
    assert bool(np.max(np.linalg.norm(np.diff(line.toe, axis=0), axis=1)) < 3.0) is True


def test_spiral_keeps_the_slope_of_the_face_on_both_passes() -> None:
    line = ramp_lines().spiral(bare_face(), ramp_bench())
    run = depths(line.toe) - depths(line.lip)

    for chosen in passes(line):
        rise = (line.lip_heights - line.toe_heights)[chosen]
        np.testing.assert_allclose(rise / BENCH_FACE_SLOPE, run[chosen], atol=BENCH_MIDDLE_TOLERANCE)


@pytest.mark.parametrize("depth", [BENCH_FACE_TOE + HALF_WIDTH + 1.0, BENCH_FACE_TOE + 20.0])
def test_cut_side_leaves_the_face_alone_where_the_ramp_runs_clear_of_it(depth: float) -> None:
    lines, face = ramp_lines(), bare_face()

    side = lines.cut_side(face, BenchEdgeFinder(circle_lines()).find(ramp_bench(depth=depth).road))

    assert bool(np.any(side.moved)) is False
    np.testing.assert_allclose(BENCH_FACE_TOE, side.toe_offsets)


def whole_ring_bench() -> Bench:
    bench = ramp_bench()
    angles = np.linspace(0.0, 360.0, len(bench.road.centreline))
    road = dataclasses.replace(bench.road, centreline=circle_points(angles, BENCH_RAMP_DEPTH))
    return dataclasses.replace(bench, road=road)


@pytest.mark.parametrize("bench", [ramp_bench(depth=-200.0), whole_ring_bench()], ids=["none", "all"])
def test_spiral_rejects_a_bench_that_crosses_none_or_all_of_the_edge(bench: Bench) -> None:
    with pytest.raises(ValueError, match="must cross some, but not all"):
        ramp_lines().spiral(bare_face(), bench)


def cut_lip_angles(bench: Bench) -> FloatArray:
    return angles_of(ramp_lines().cut_lip(bare_face(), bench).points)


@pytest.mark.parametrize("clockwise", [False, True])
def test_cut_lip_runs_down_the_ramp_where_the_cut_is_at_least_a_metre_high(clockwise: bool) -> None:
    low, high = BENCH_RAMP_ANGLES
    share = WALL_MIN_HEIGHT / BENCH_FACE_RISE
    start = high - share * (high - low) if clockwise else low + share * (high - low)

    angles = cut_lip_angles(ramp_bench(clockwise))

    assert start == pytest.approx(float(angles[0]), abs=1.0)
    assert bool(np.all(np.diff(angles) < 0.0) if clockwise else np.all(np.diff(angles) > 0.0)) is True


def test_cut_lip_carries_the_face_the_direction_and_the_widest_setback() -> None:
    bench = ramp_bench(True)

    lip = ramp_lines().cut_lip(bare_face(), bench)

    bare_lip = BENCH_FACE_TOE - BENCH_FACE_RISE / BENCH_FACE_SLOPE
    assert (bench.face, True) == (lip.face, lip.clockwise)
    assert bare_lip - float(np.min(depths(lip.points))) == pytest.approx(lip.setback, abs=BENCH_MIDDLE_TOLERANCE)
