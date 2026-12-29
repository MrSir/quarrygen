import numpy as np
import pytest

from quarrygen.constants import ROCK_FOOTPRINT_RATIO
from quarrygen.services.geometry.arrays import BoolArray
from quarrygen.services.rocks.rock_ground import KeepOut, RockGround
from tests.constants.rocks import ROCK_GRID_SHAPE, ROCK_GRID_SPACING, ROCK_ROAD_ROW


def road_mask() -> BoolArray:
    mask = np.zeros(ROCK_GRID_SHAPE, dtype=np.bool_)
    mask[ROCK_ROAD_ROW, :] = True
    return mask


def keep_out(clearance: float) -> KeepOut:
    return KeepOut(road_mask(), clearance, 3.0, ROCK_GRID_SPACING)


@pytest.mark.parametrize(
    ("distance", "allowed"),
    [(0.0, False), (1.0, False), (4.0, False), (5.0, True), (20.0, True)],
)
def test_keep_out_needs_the_radius_the_clearance_and_one_cell(distance: float, allowed: bool) -> None:
    point = np.array([10.0, ROCK_ROAD_ROW + distance])

    assert allowed == keep_out(clearance=2.0).allows(point, 1.0)


def test_keep_out_clamps_a_point_off_the_map_to_its_edge() -> None:
    assert keep_out(clearance=1.0).allows(np.array([-500.0, 500.0]), 1.0)
    assert not keep_out(clearance=1.0).allows(np.array([500.0, float(ROCK_ROAD_ROW)]), 1.0)


def test_ground_refuses_a_rock_whose_footprint_reaches_a_keep_out() -> None:
    ground = RockGround(np.zeros(ROCK_GRID_SHAPE), (keep_out(clearance=1.0),), ROCK_GRID_SPACING)
    point = np.array([10.0, ROCK_ROAD_ROW + 4.0])

    assert ground.allows(point, 1.0 / ROCK_FOOTPRINT_RATIO)
    assert not ground.allows(point, 3.0 / ROCK_FOOTPRINT_RATIO)


def test_ground_height_is_the_lowest_under_the_rock() -> None:
    rows, columns = np.mgrid[0 : ROCK_GRID_SHAPE[0], 0 : ROCK_GRID_SHAPE[1]]
    ground = RockGround((rows * 1.0 + columns * 2.0), (), ROCK_GRID_SPACING)

    assert pytest.approx(10.0 * 2.0 + 20.0 - 2.0 * 1.0) == ground.height(np.array([10.0, 20.0]), 2.0)


@pytest.mark.parametrize("clearance", [float(max(ROCK_GRID_SHAPE)), 1e12, 1.7e308])
def test_a_huge_clearance_keeps_rocks_off_the_whole_map(clearance: float) -> None:
    subject = keep_out(clearance)

    assert not any(subject.allows(np.array([10.0, float(row)]), 1.0) for row in range(ROCK_GRID_SHAPE[0]))
