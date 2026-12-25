import numpy as np
import pytest

from quarrygen.services.roads.road import FixedGrade, Road
from quarrygen.services.roads.road_footprint import RoadFootprint
from tests.constants.geometry import GRID_SPACING
from tests.constants.roads import (
    CARVE_GRID_SHAPE,
    CARVE_ROAD_END,
    CARVE_ROAD_HEIGHT,
    CARVE_ROAD_START,
    CARVE_ROAD_WIDTH,
    ROAD_SURFACES,
)

ROAD_ROW = int(CARVE_ROAD_START[1])
MIDDLE_COLUMN = int((CARVE_ROAD_START[0] + CARVE_ROAD_END[0]) / 2.0)
HALF_WIDTH = int(CARVE_ROAD_WIDTH / 2.0)


def straight_road() -> Road:
    centreline = np.array([CARVE_ROAD_START, CARVE_ROAD_END])
    return Road(
        "track", ROAD_SURFACES[1], centreline, CARVE_ROAD_WIDTH, FixedGrade(CARVE_ROAD_HEIGHT, CARVE_ROAD_HEIGHT)
    )


@pytest.mark.parametrize(
    ("row", "column", "expected"),
    [
        (ROAD_ROW, MIDDLE_COLUMN, True),
        (ROAD_ROW + HALF_WIDTH, MIDDLE_COLUMN, True),
        (ROAD_ROW - HALF_WIDTH, MIDDLE_COLUMN, True),
        (ROAD_ROW + HALF_WIDTH + 1, MIDDLE_COLUMN, False),
        (ROAD_ROW, int(CARVE_ROAD_END[0]) + HALF_WIDTH, True),
        (ROAD_ROW, int(CARVE_ROAD_END[0]) + HALF_WIDTH + 1, False),
        (ROAD_ROW, int(CARVE_ROAD_START[0]) - HALF_WIDTH, True),
        (ROAD_ROW, int(CARVE_ROAD_START[0]) - HALF_WIDTH - 1, False),
        (ROAD_ROW + HALF_WIDTH, int(CARVE_ROAD_START[0]) - HALF_WIDTH, False),
    ],
)
def test_area_marks_the_vertices_within_half_the_width_and_between_the_ends(
    row: int,
    column: int,
    expected: bool,
) -> None:
    assert expected is bool(RoadFootprint(CARVE_GRID_SHAPE).area(straight_road()).mask[row, column])


def test_area_is_a_mask_over_the_whole_grid() -> None:
    mask = RoadFootprint(CARVE_GRID_SHAPE).area(straight_road()).mask

    assert (CARVE_GRID_SHAPE, np.dtype(np.bool_)) == (mask.shape, mask.dtype)


def test_area_carries_the_road_name_and_surface() -> None:
    area = RoadFootprint(CARVE_GRID_SHAPE).area(straight_road())

    assert ("track", ROAD_SURFACES[1]) == (area.name, area.surface)


def test_area_follows_the_spacing() -> None:
    mask = RoadFootprint(CARVE_GRID_SHAPE, GRID_SPACING).area(straight_road()).mask

    assert [True, True, False] == [
        bool(mask[ROAD_ROW // 2, MIDDLE_COLUMN // 2]),
        bool(mask[ROAD_ROW // 2 + 1, MIDDLE_COLUMN // 2]),
        bool(mask[ROAD_ROW // 2 + 2, MIDDLE_COLUMN // 2]),
    ]
