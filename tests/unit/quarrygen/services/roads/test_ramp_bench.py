import dataclasses

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import Ramp, RampBench
from quarrygen.services.roads.ramp_bench import BenchBuilder
from quarrygen.services.roads.ramp_builder import RampRoads, RampSpec
from quarrygen.services.roads.road import Road, SetHeights
from tests.bench_circle import circle_points, depths
from tests.constants.roads import ENTRANCE_RAMP, RAMP_BENCH, ROAD_LINK_LENGTH, ROAD_SURFACES

DEPTH = 20.0
WALL_VERGE, EDGE_VERGE, FILL_SLOPE = RAMP_BENCH
WIDTH = ENTRANCE_RAMP[0]


def road(name: str, angles: tuple[float, float], heights: tuple[float, float]) -> Road:
    centreline = circle_points(np.linspace(*angles, 21), DEPTH)
    return Road(name, ROAD_SURFACES[0], centreline, WIDTH, SetHeights(np.linspace(*heights, 21)))


def ramp_roads(clockwise: bool, with_foot: bool) -> RampRoads:
    turn = -1.0 if clockwise else 1.0
    foot = road("foot", (turn * 60.0, turn * 80.0), (0.0, 0.0)) if with_foot else None
    return RampRoads(
        road("top", (0.0, turn * 20.0), (12.0, 12.0)), road("ramp", (turn * 20.0, turn * 60.0), (12.0, 0.0)), foot
    )


def bench_road(clockwise: bool, with_foot: bool = True) -> Road:
    ramp = dataclasses.replace(Ramp(*ENTRANCE_RAMP), clockwise=clockwise)
    spec = RampSpec("entrance_ramp", ramp, 0, ROAD_SURFACES[1], ROAD_SURFACES[0], ROAD_LINK_LENGTH)
    bench = BenchBuilder(RampBench(*RAMP_BENCH)).build(spec, ramp_roads(clockwise, with_foot))
    assert (0, clockwise) == (bench.face, bench.clockwise)
    return bench.road


def reach(points: FloatArray) -> tuple[float, float]:
    found = depths(points)
    return float(np.min(found)), float(np.max(found))


@pytest.mark.parametrize("clockwise", [False, True])
def test_build_widens_the_ramp_by_its_verges_towards_the_wall(clockwise: bool) -> None:
    built = bench_road(clockwise)
    middle = DEPTH - (WALL_VERGE - EDGE_VERGE) / 2.0

    assert WIDTH + WALL_VERGE + EDGE_VERGE == built.width
    assert (pytest.approx(middle, abs=0.05), pytest.approx(middle, abs=0.05)) == reach(built.centreline)
    assert DEPTH - WIDTH / 2.0 - WALL_VERGE == pytest.approx(middle - built.width / 2.0)


@pytest.mark.parametrize(("with_foot", "count"), [(True, 61), (False, 41)])
def test_build_joins_the_links_and_the_ramp_into_one_road_at_their_heights(with_foot: bool, count: int) -> None:
    built = bench_road(False, with_foot)

    expected = np.concatenate([np.full(21, 12.0), np.linspace(12.0, 0.0, 21)[1:], np.zeros(20)])[:count]
    np.testing.assert_allclose(expected, built.heights())
    assert (count, FILL_SLOPE, ROAD_SURFACES[1]) == (len(built.centreline), built.fill_slope, built.surface)
    assert built.name.startswith("entrance_ramp")
    assert built.name != "entrance_ramp"
