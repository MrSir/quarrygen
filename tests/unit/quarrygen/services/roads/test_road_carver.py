import dataclasses

import numpy as np
import pytest

from quarrygen.constants import SHOULDER_BLEND_MAX_GRADE
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.quarry_layout import Shoulder
from quarrygen.services.roads.road import FixedGrade, Road
from quarrygen.services.roads.road_carver import GridWindows, RoadCarver, near_polyline
from quarrygen.services.roads.road_footprint import RoadFootprint
from tests.constants.geometry import GRID_SPACING
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.roads import (
    CARVE_EDGE_MISMATCH,
    CARVE_GRID_SHAPE,
    CARVE_HIGH_CORNER,
    CARVE_OFF_GRID_CENTRE_Y,
    CARVE_ROAD_END,
    CARVE_ROAD_HEIGHT,
    CARVE_ROAD_START,
    CARVE_ROAD_WIDTH,
    CARVE_TERRAIN_GRADE,
    FLAT_GROUND_HEIGHT,
    FLAT_ROAD_HEIGHTS,
    PARALLEL_GRID_SHAPE,
    PARALLEL_GROUND_HEIGHT,
    PARALLEL_ROAD_ROW,
    PARALLEL_ROAD_WIDTH,
    PARALLEL_ROADS,
    PARALLEL_SEEDS,
    PARALLEL_SHOULDER,
    ROAD_CROSSFALL,
    ROAD_SHOULDER,
    ROAD_SURFACES,
)

ROAD_ROW = int(CARVE_ROAD_START[1])
MIDDLE_COLUMN = int((CARVE_ROAD_START[0] + CARVE_ROAD_END[0]) / 2.0)
HALF_WIDTH = CARVE_ROAD_WIDTH / 2.0
SHOULDER_WIDTH, SHOULDER_SLOPE = ROAD_SHOULDER
EDGE_HEIGHT = CARVE_ROAD_HEIGHT - ROAD_CROSSFALL * HALF_WIDTH
BLEND_CAP = SHOULDER_WIDTH * SHOULDER_BLEND_MAX_GRADE
SHOULDER_STEPS = np.arange(10, dtype=np.float64)


def straight_road(centre_y: float = CARVE_ROAD_START[1]) -> Road:
    centreline = np.array([[CARVE_ROAD_START[0], centre_y], [CARVE_ROAD_END[0], centre_y]])
    return Road(
        "track", ROAD_SURFACES[0], centreline, CARVE_ROAD_WIDTH, FixedGrade(CARVE_ROAD_HEIGHT, CARVE_ROAD_HEIGHT)
    )


def low_ground() -> FloatArray:
    ground = np.zeros(CARVE_GRID_SHAPE)
    ground[0, 0] = CARVE_HIGH_CORNER
    return ground


def falling_ground() -> FloatArray:
    rows = np.arange(CARVE_GRID_SHAPE[0], dtype=np.float64)
    edge_distances = np.maximum(np.abs(rows - ROAD_ROW) - HALF_WIDTH, 0.0)
    column = CARVE_ROAD_HEIGHT - SHOULDER_SLOPE * edge_distances
    return np.repeat(column[:, np.newaxis], CARVE_GRID_SHAPE[1], axis=1)


def level_ground(height: float) -> FloatArray:
    ground = np.full(CARVE_GRID_SHAPE, height)
    ground[0, 0] = 0.0
    return ground


def sloping_ground(rise: float, mismatch: float) -> FloatArray:
    rows = np.arange(CARVE_GRID_SHAPE[0], dtype=np.float64)
    edge_distances = np.maximum(np.abs(rows - ROAD_ROW) - HALF_WIDTH, 0.0)
    column = EDGE_HEIGHT + mismatch + rise * edge_distances
    return np.repeat(column[:, np.newaxis], CARVE_GRID_SHAPE[1], axis=1)


def blend(steps: FloatArray) -> FloatArray:
    return np.asarray(np.minimum(steps / SHOULDER_WIDTH, 1.0), dtype=np.float64)


def nothing_protected() -> BoolArray:
    return np.zeros(CARVE_GRID_SHAPE, dtype=np.bool_)


def carve(ground: FloatArray, protected: BoolArray | None = None, road: Road | None = None) -> FloatArray:
    carver = RoadCarver(ROAD_CROSSFALL, Shoulder(*ROAD_SHOULDER))
    return carver.carve(
        ground,
        straight_road() if road is None else road,
        nothing_protected() if protected is None else protected,
    )


def road_with_fill(fill_slope: float | None) -> Road:
    return dataclasses.replace(straight_road(), fill_slope=fill_slope)


def steepest_step(ground: FloatArray, shoulder: Shoulder, road: Road) -> float:
    carved = RoadCarver(ROAD_CROSSFALL, shoulder).carve(ground, road, nothing_protected())
    return float(np.max(np.abs(np.diff(cross_section(carved)))[int(HALF_WIDTH) + 1 :]))


@pytest.mark.parametrize(("cut_slope", "expected"), [(None, SHOULDER_SLOPE), (4.0, 4.0), (0.5, 0.5)])
def test_carve_cuts_into_high_ground_at_the_cut_slope(cut_slope: float | None, expected: float) -> None:
    shoulder = Shoulder(SHOULDER_WIDTH, SHOULDER_SLOPE, cut_slope)

    assert expected == pytest.approx(
        steepest_step(level_ground(4.0 * CARVE_ROAD_HEIGHT), shoulder, road_with_fill(9.0))
    )


@pytest.mark.parametrize(("fill_slope", "expected"), [(None, SHOULDER_SLOPE), (4.0, 4.0), (0.75, 0.75)])
def test_carve_fills_down_to_low_ground_at_the_fill_slope_of_the_road(
    fill_slope: float | None, expected: float
) -> None:
    shoulder = Shoulder(SHOULDER_WIDTH, SHOULDER_SLOPE, 9.0)

    assert expected == pytest.approx(steepest_step(low_ground(), shoulder, road_with_fill(fill_slope)))


def cross_section(heights: FloatArray) -> FloatArray:
    return np.asarray(heights[ROAD_ROW:, MIDDLE_COLUMN], dtype=np.float64)


def test_grid_windows_around_covers_the_centreline_and_the_reach() -> None:
    window = GridWindows(CARVE_GRID_SHAPE).around(np.array([[15.0, 20.0], [45.0, 20.0]]), 6.0)

    assert (slice(14, 27), slice(9, 52), (13, 43, 2)) == (window.rows, window.columns, window.points.shape)
    np.testing.assert_allclose([[9.0, 14.0], [51.0, 26.0]], [window.points[0, 0], window.points[-1, -1]])


def test_grid_windows_around_stays_inside_the_grid() -> None:
    window = GridWindows(CARVE_GRID_SHAPE).around(np.array([[2.0, 3.0], [5.0, 3.0]]), 6.0)

    assert (slice(0, 10), slice(0, 12)) == (window.rows, window.columns)
    np.testing.assert_allclose([0.0, 0.0], window.points[0, 0])


def test_grid_windows_around_scales_by_the_spacing() -> None:
    window = GridWindows(CARVE_GRID_SHAPE, GRID_SPACING).around(np.array([[10.0, 10.0], [20.0, 10.0]]), 4.0)

    assert (slice(3, 8), slice(3, 13)) == (window.rows, window.columns)
    np.testing.assert_allclose([[6.0, 6.0], [24.0, 14.0]], [window.points[0, 0], window.points[-1, -1]])


def test_grid_windows_around_a_centreline_off_the_grid_is_empty() -> None:
    window = GridWindows(CARVE_GRID_SHAPE).around(np.array([[1000.0, 1000.0], [1010.0, 1000.0]]), 6.0)

    assert 0 == window.points.size


def test_carve_crowns_the_road_at_the_crossfall() -> None:
    expected = [CARVE_ROAD_HEIGHT - ROAD_CROSSFALL * distance for distance in (0.0, 1.0, HALF_WIDTH)]

    np.testing.assert_allclose(expected, cross_section(carve(low_ground()))[:3])


def test_carve_crowns_both_sides_alike() -> None:
    carved = carve(low_ground())

    np.testing.assert_allclose(
        carved[ROAD_ROW - 2 : ROAD_ROW + 3, MIDDLE_COLUMN],
        carved[ROAD_ROW + 2 : ROAD_ROW - 3 : -1, MIDDLE_COLUMN],
    )


def test_carve_shoulder_blends_back_to_the_terrain_over_the_shoulder_width() -> None:
    ground = np.full(CARVE_GRID_SHAPE, CARVE_ROAD_HEIGHT)
    ground[0, 0] = 0.0
    edge = CARVE_ROAD_HEIGHT - ROAD_CROSSFALL * HALF_WIDTH
    expected = [edge + (CARVE_ROAD_HEIGHT - edge) * min(step / SHOULDER_WIDTH, 1.0) for step in range(7)]

    np.testing.assert_allclose(expected, cross_section(carve(ground))[2:9])


def test_carve_batter_over_low_ground_falls_at_the_shoulder_slope() -> None:
    edge = CARVE_ROAD_HEIGHT - ROAD_CROSSFALL * HALF_WIDTH
    expected = [max(edge - SHOULDER_SLOPE * step, 0.0) for step in range(10)]

    np.testing.assert_allclose(expected, cross_section(carve(low_ground()))[2:12], atol=FLOAT_TOLERANCE)


def test_carve_shoulder_is_never_steeper_than_the_shoulder_slope_over_flat_ground() -> None:
    steps = np.abs(np.diff(cross_section(carve(low_ground()))))

    assert float(np.max(steps)) <= SHOULDER_SLOPE + FLOAT_TOLERANCE


def test_carve_shoulder_is_never_steeper_than_the_shoulder_slope_or_the_terrain() -> None:
    ground = falling_ground()
    carved = carve(ground)

    steps = np.abs(np.diff(cross_section(carved)))
    terrain_steps = np.abs(np.diff(cross_section(ground)))

    assert [] == [
        (index, float(step))
        for index, step in enumerate(steps)
        if step > max(SHOULDER_SLOPE, float(terrain_steps[index])) + FLOAT_TOLERANCE
    ]


def test_carve_leaves_ground_beyond_the_batter_alone() -> None:
    carved = carve(low_ground())

    np.testing.assert_array_equal(np.zeros(CARVE_GRID_SHAPE[0] - ROAD_ROW - 12), cross_section(carved)[12:])


def test_carve_leaves_ground_past_the_road_ends_alone() -> None:
    carved = carve(low_ground())

    assert [CARVE_ROAD_HEIGHT - ROAD_CROSSFALL, 0.0, 0.0] == pytest.approx([
        float(carved[ROAD_ROW, int(CARVE_ROAD_END[0] + 1.0)]),
        float(carved[ROAD_ROW, int(CARVE_ROAD_END[0] + HALF_WIDTH + 1.0)]),
        float(carved[ROAD_ROW, int(CARVE_ROAD_START[0] - HALF_WIDTH - 1.0)]),
    ])


def test_carve_leaves_protected_cells_outside_the_road_alone() -> None:
    protected = nothing_protected()
    protected[ROAD_ROW + 4, MIDDLE_COLUMN] = True

    carved = carve(low_ground(), protected)

    assert [0.0, True] == [
        float(carved[ROAD_ROW + 4, MIDDLE_COLUMN]),
        bool(carved[ROAD_ROW + 4, MIDDLE_COLUMN + 1] > 0.0),
    ]


def test_carve_still_carves_protected_cells_on_the_road() -> None:
    protected = nothing_protected()
    protected[ROAD_ROW + 1, MIDDLE_COLUMN] = True

    carved = carve(low_ground(), protected)

    assert CARVE_ROAD_HEIGHT - ROAD_CROSSFALL == pytest.approx(float(carved[ROAD_ROW + 1, MIDDLE_COLUMN]))


def test_carve_returns_new_heights_and_keeps_the_input() -> None:
    ground = low_ground()

    carved = carve(ground)

    np.testing.assert_array_equal(low_ground(), ground)
    assert carved is not ground


@pytest.mark.parametrize("step", [0.15, -0.15])
def test_carve_shoulder_blends_a_step_within_the_cap_linearly_over_the_shoulder_width(step: float) -> None:
    expected = EDGE_HEIGHT + step * blend(SHOULDER_STEPS)

    np.testing.assert_allclose(expected, cross_section(carve(level_ground(EDGE_HEIGHT + step)))[2:12])


@pytest.mark.parametrize("step", [1.0, -1.0])
def test_carve_shoulder_clips_the_step_at_the_edge_to_the_cap_and_blends_it_linearly(step: float) -> None:
    rise = np.sign(step) * (abs(step) - BLEND_CAP)
    expected = EDGE_HEIGHT + np.sign(step) * np.minimum(
        abs(rise) + BLEND_CAP * blend(SHOULDER_STEPS), SHOULDER_SLOPE * SHOULDER_STEPS
    )

    np.testing.assert_allclose(expected, cross_section(carve(level_ground(EDGE_HEIGHT + step)))[2:12])


@pytest.mark.parametrize("step", [5.0, -5.0])
def test_carve_shoulder_takes_a_large_step_up_with_the_batter_at_the_shoulder_slope(step: float) -> None:
    expected = EDGE_HEIGHT + np.sign(step) * np.minimum(SHOULDER_SLOPE * SHOULDER_STEPS, abs(step))

    np.testing.assert_allclose(expected, cross_section(carve(level_ground(EDGE_HEIGHT + step)))[2:12])


@pytest.mark.parametrize("direction", [1.0, -1.0])
def test_carve_shoulder_follows_terrain_rising_or_falling_away_from_the_edge(direction: float) -> None:
    ground = sloping_ground(direction * CARVE_TERRAIN_GRADE, direction * CARVE_EDGE_MISMATCH)
    expected = EDGE_HEIGHT + direction * (
        CARVE_EDGE_MISMATCH * blend(SHOULDER_STEPS) + CARVE_TERRAIN_GRADE * SHOULDER_STEPS
    )

    np.testing.assert_allclose(expected, cross_section(carve(ground))[2:12])


@pytest.mark.parametrize("direction", [1.0, -1.0])
def test_carve_shoulder_follows_the_terrain_where_it_turns_back_across_the_road_level(direction: float) -> None:
    ground = sloping_ground(direction * CARVE_TERRAIN_GRADE, -direction * CARVE_EDGE_MISMATCH)

    np.testing.assert_allclose(
        np.concatenate([[EDGE_HEIGHT], cross_section(ground)[3:12]]), cross_section(carve(ground))[2:12]
    )


def test_carve_shoulder_samples_the_terrain_at_the_road_edge_between_grid_vertices() -> None:
    edge_y = CARVE_OFF_GRID_CENTRE_Y + HALF_WIDTH
    rows = np.arange(CARVE_GRID_SHAPE[0], dtype=np.float64)
    column = EDGE_HEIGHT + CARVE_EDGE_MISMATCH + CARVE_TERRAIN_GRADE * (rows - edge_y)
    ground = np.repeat(column[:, np.newaxis], CARVE_GRID_SHAPE[1], axis=1)
    steps = rows[ROAD_ROW + 3 : ROAD_ROW + 11] - edge_y
    expected = EDGE_HEIGHT + CARVE_EDGE_MISMATCH * blend(steps) + CARVE_TERRAIN_GRADE * steps

    carved = carve(ground, road=straight_road(CARVE_OFF_GRID_CENTRE_Y))

    np.testing.assert_allclose(expected, cross_section(carved)[3:11])


def test_near_polyline_marks_the_cells_within_reach_and_no_others() -> None:
    shape = (20, 30)

    mask = near_polyline(GridWindows(shape, 1.0), shape, np.array([[5.0, 10.0], [15.0, 10.0]]), 2.0)

    assert mask[10, 10]
    assert mask[12, 10]
    assert mask[8, 15]
    assert mask[10, 17]
    assert not mask[13, 10]
    assert not mask[10, 18]
    assert not mask[0, 0]


def parallel_road(row: float, height: float) -> Road:
    centreline = np.array([[-10.0, row], [PARALLEL_GRID_SHAPE[1] + 10.0, row]])
    return Road("track", ROAD_SURFACES[0], centreline, PARALLEL_ROAD_WIDTH, FixedGrade(height, height))


def carve_parallel(ground: float, first: Road, second: Road, shoulder: Shoulder) -> tuple[FloatArray, FloatArray]:
    carver = RoadCarver(ROAD_CROSSFALL, shoulder)
    before = carver.carve(np.full(PARALLEL_GRID_SHAPE, ground), first, np.zeros(PARALLEL_GRID_SHAPE, dtype=np.bool_))
    protected = RoadFootprint(PARALLEL_GRID_SHAPE).area(first).mask
    after = carver.carve(before, second, protected)
    np.testing.assert_array_equal(before[protected], after[protected])
    return before, after


def steepest_down_the_grid(heights: FloatArray) -> float:
    return float(np.max(np.abs(np.diff(heights, axis=0))))


@pytest.mark.parametrize(("gap", "first_height", "second_height"), PARALLEL_ROADS)
def test_carve_meets_a_protected_road_beside_it_without_a_sheer_step(
    gap: float, first_height: float, second_height: float
) -> None:
    shoulder = Shoulder(*PARALLEL_SHOULDER)

    _, carved = carve_parallel(
        PARALLEL_GROUND_HEIGHT,
        parallel_road(PARALLEL_ROAD_ROW, first_height),
        parallel_road(PARALLEL_ROAD_ROW + gap, second_height),
        shoulder,
    )

    assert steepest_down_the_grid(carved) <= shoulder.steepest_cut() + FLOAT_TOLERANCE


@pytest.mark.parametrize("seed", range(PARALLEL_SEEDS))
def test_carve_beside_a_protected_road_is_never_steeper_than_the_batters(seed: int) -> None:
    source = np.random.default_rng(seed)
    cut_slope, fill_slope = source.uniform(0.8, 5.7, 2)
    ground, first_height = source.uniform(10.0, 20.0, 2)
    gap = float(source.integers(11, 17))
    room = max(cut_slope, fill_slope) * (gap - PARALLEL_ROAD_WIDTH - 1.0)
    second_height = first_height + source.choice([-1.0, 1.0]) * room

    _, carved = carve_parallel(
        ground,
        parallel_road(PARALLEL_ROAD_ROW, first_height),
        parallel_road(PARALLEL_ROAD_ROW + gap, second_height),
        Shoulder(PARALLEL_SHOULDER[0], fill_slope, cut_slope),
    )

    assert steepest_down_the_grid(carved) <= max(cut_slope, fill_slope) + SHOULDER_BLEND_MAX_GRADE


@pytest.mark.parametrize("height", FLAT_ROAD_HEIGHTS)
def test_carve_runs_the_batter_all_the_way_to_flat_ground(height: float) -> None:
    ground = np.full(CARVE_GRID_SHAPE, FLAT_GROUND_HEIGHT)
    road = dataclasses.replace(straight_road(), height_rule=FixedGrade(height, height))
    edge = height - ROAD_CROSSFALL * HALF_WIDTH
    change = FLAT_GROUND_HEIGHT - edge
    run = SHOULDER_SLOPE * SHOULDER_STEPS

    carved = cross_section(carve(ground, road=road))[int(HALF_WIDTH) :]

    assert float(np.max(np.abs(np.diff(carved)))) <= SHOULDER_SLOPE + FLOAT_TOLERANCE
    np.testing.assert_allclose(edge + np.clip(change, -run, run)[1:4], carved[1:4], atol=ROAD_CROSSFALL * HALF_WIDTH)
    np.testing.assert_allclose(FLAT_GROUND_HEIGHT, carved[10:])


def test_resurface_lays_the_crowned_road_and_leaves_everything_beside_it_alone() -> None:
    ground = sloping_ground(CARVE_TERRAIN_GRADE, 3.0)
    kept = ground.copy()

    result = RoadCarver(ROAD_CROSSFALL, Shoulder(*ROAD_SHOULDER)).resurface(ground, straight_road())

    distances = np.abs(np.arange(CARVE_GRID_SHAPE[0]) - ROAD_ROW)
    on_road = distances <= HALF_WIDTH
    np.testing.assert_allclose(
        CARVE_ROAD_HEIGHT - ROAD_CROSSFALL * distances[on_road], result[on_road, MIDDLE_COLUMN], atol=FLOAT_TOLERANCE
    )
    np.testing.assert_array_equal(ground[~on_road], result[~on_road])
    np.testing.assert_array_equal(kept, ground)


def test_resurface_is_the_carved_road_surface_on_the_road() -> None:
    carver = RoadCarver(ROAD_CROSSFALL, Shoulder(*ROAD_SHOULDER))
    footprint = RoadFootprint(CARVE_GRID_SHAPE).area(straight_road()).mask

    carved = carver.carve(low_ground(), straight_road(), nothing_protected())
    resurfaced = carver.resurface(low_ground(), straight_road())

    np.testing.assert_allclose(carved[footprint], resurfaced[footprint])
