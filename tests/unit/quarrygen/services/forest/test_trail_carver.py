import numpy as np
import pytest

from quarrygen.services.forest.forest_mask import ForestPaths, ViewpointGeometry
from quarrygen.services.forest.trail_carver import GradeLimited, GridHeights, TrailCarver, TrailResult
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import Forest, Trail, Viewpoint
from quarrygen.services.roads.road import Road
from tests.constants.forest import (
    FOREST_TEST,
    TRAIL_CARVE_BERM_ROWS,
    TRAIL_CARVE_CROSSFALL,
    TRAIL_CARVE_FLAT_ROWS,
    TRAIL_CARVE_GRID_SHAPE,
    TRAIL_CARVE_MAX_GRADE,
    TRAIL_CARVE_RIM_POINT,
    TRAIL_CARVE_SLOPE,
    TRAIL_CARVE_TRAIL_ROW,
    TRAIL_CARVE_TRAIL_SPAN,
    TRAIL_CARVE_VIEWPOINT,
)
from tests.constants.layout import FLOAT_TOLERANCE

TRAIL = Trail(*FOREST_TEST[2])


class LevelRule:
    def __init__(self, height: float) -> None:
        self._height = height

    def heights(self, centreline: FloatArray) -> FloatArray:
        return np.full(len(centreline), self._height)


def line(start: tuple[float, float], end: tuple[float, float], count: int) -> FloatArray:
    return np.linspace(start, end, count)


def level_road(x: float, height: float) -> Road:
    return Road("level_road", "Dirt", line((x, -5.0), (x, 5.0), 11), 2.0, LevelRule(height))


def sloped_heights() -> FloatArray:
    rows, columns = np.indices(TRAIL_CARVE_GRID_SHAPE, dtype=np.float64)
    return np.asarray(TRAIL_CARVE_SLOPE * columns + TRAIL_CARVE_SLOPE * rows, dtype=np.float64)


def forest() -> Forest:
    viewpoint = Viewpoint(*TRAIL_CARVE_VIEWPOINT)
    return Forest(2.0, 30.0, Trail(1.5, 1.0, TRAIL.points, "LooseDirt", TRAIL_CARVE_MAX_GRADE, 1.5), (viewpoint,))


def paths() -> ForestPaths:
    first, last = TRAIL_CARVE_TRAIL_SPAN
    trail = line((first, TRAIL_CARVE_TRAIL_ROW), (last, TRAIL_CARVE_TRAIL_ROW), int(last - first) + 1)
    rim = np.asarray(TRAIL_CARVE_RIM_POINT)
    geometry = ViewpointGeometry(
        Viewpoint(*TRAIL_CARVE_VIEWPOINT), rim, np.array([rim[0], TRAIL_CARVE_TRAIL_ROW]), np.zeros((2, 2))
    )
    return ForestPaths(trail, (geometry,))


def no_cells() -> BoolArray:
    return np.zeros(TRAIL_CARVE_GRID_SHAPE, dtype=np.bool_)


def carve(footprints: BoolArray | None = None, berms: BoolArray | None = None) -> TrailResult:
    return TrailCarver(forest(), TRAIL_CARVE_CROSSFALL, 1.0).carve(
        sloped_heights(),
        paths(),
        (),
        no_cells() if footprints is None else footprints,
        no_cells() if berms is None else berms,
    )


def grades(heights: FloatArray, points: FloatArray) -> FloatArray:
    sampled = GridSampler(heights, 1.0).sample(points)
    return np.asarray(np.abs(np.diff(sampled)) / np.linalg.norm(np.diff(points, axis=0), axis=1), dtype=np.float64)


def spur_points(end_offset: float) -> FloatArray:
    rim_x, rim_y = TRAIL_CARVE_RIM_POINT
    end = rim_y - end_offset
    return line((rim_x, TRAIL_CARVE_TRAIL_ROW), (rim_x, end), int(end - TRAIL_CARVE_TRAIL_ROW) + 1)


def test_grade_limited_keeps_terrain_already_within_the_grade() -> None:
    centreline = line((0.0, 0.0), (20.0, 0.0), 21)
    terrain = GridHeights(np.asarray(np.broadcast_to(0.1 * np.arange(30.0), (5, 30))), 1.0)

    result = GradeLimited(terrain, 0.15, (), TRAIL_CARVE_CROSSFALL).heights(centreline)

    np.testing.assert_allclose(0.1 * np.arange(21.0), result, atol=FLOAT_TOLERANCE)


def test_grade_limited_cuts_a_steeper_slope_to_the_grade_midway_between_cut_and_fill() -> None:
    centreline = line((0.0, 0.0), (20.0, 0.0), 21)
    terrain = GridHeights(np.asarray(np.broadcast_to(0.5 * np.arange(30.0), (5, 30))), 1.0)

    result = GradeLimited(terrain, 0.1, (), TRAIL_CARVE_CROSSFALL).heights(centreline)

    np.testing.assert_allclose(0.1 * np.arange(21.0) + 4.0, result, atol=FLOAT_TOLERANCE)


def test_grade_limited_never_exceeds_the_grade_over_rough_ground() -> None:
    centreline = line((0.0, 0.0), (20.0, 0.0), 21)
    terrain = GridHeights(np.asarray(np.broadcast_to(np.where(np.arange(30) % 3 == 0, 2.0, 0.0), (5, 30))), 1.0)

    result = GradeLimited(terrain, 0.15, (), TRAIL_CARVE_CROSSFALL).heights(centreline)

    assert float(np.max(np.abs(np.diff(result)))) <= 0.15 + FLOAT_TOLERANCE


def test_grade_limited_meets_a_road_it_joins_at_the_road_surface_less_the_crossfall() -> None:
    centreline = line((0.0, 0.0), (20.0, 0.0), 21)
    terrain = GridHeights(np.zeros((5, 30)), 1.0)

    result = GradeLimited(terrain, 0.15, (level_road(0.0, 1.0),), TRAIL_CARVE_CROSSFALL).heights(centreline)

    assert [1.0, 1.0 - TRAIL_CARVE_CROSSFALL] == pytest.approx(result[:2].tolist(), abs=FLOAT_TOLERANCE)
    assert float(np.max(np.abs(np.diff(result)))) <= 0.15 + FLOAT_TOLERANCE
    assert 0.0 == pytest.approx(float(result[-1]), abs=FLOAT_TOLERANCE)


def test_grade_limited_rejects_roads_it_cannot_join_within_the_grade() -> None:
    centreline = line((0.0, 0.0), (10.0, 0.0), 11)
    terrain = GridHeights(np.zeros((5, 30)), 1.0)
    pins = (level_road(0.0, 0.0), level_road(10.0, 5.0))

    with pytest.raises(ValueError, match="cannot meet the roads it joins within a grade of 0.15"):
        GradeLimited(terrain, 0.15, pins, TRAIL_CARVE_CROSSFALL).heights(centreline)


def test_grid_heights_samples_between_the_vertices() -> None:
    result = GridHeights(np.array([[0.0, 2.0], [4.0, 6.0]]), 2.0).evaluate(np.array([[1.0, 1.0], [2.0, 0.0]]))

    np.testing.assert_allclose([3.0, 2.0], result)


def test_trail_carver_keeps_the_trail_within_its_grade() -> None:
    result = carve()

    assert float(np.max(grades(result.heights, paths().trail))) <= TRAIL_CARVE_MAX_GRADE + FLOAT_TOLERANCE
    assert float(np.max(grades(sloped_heights(), paths().trail))) > TRAIL_CARVE_MAX_GRADE


def test_trail_carver_keeps_each_spur_within_the_grade_up_to_the_fence_offset() -> None:
    result = carve()

    spur = spur_points(Viewpoint(*TRAIL_CARVE_VIEWPOINT).fence_offset)

    assert float(np.max(grades(result.heights, spur))) <= TRAIL_CARVE_MAX_GRADE + FLOAT_TOLERANCE


def test_trail_carver_leaves_the_main_trail_flat_as_it_was_benched_when_a_spur_joins_it() -> None:
    without_spurs = TrailCarver(forest(), TRAIL_CARVE_CROSSFALL, 1.0).carve(
        sloped_heights(), ForestPaths(paths().trail, ()), (), no_cells(), no_cells()
    )

    result = carve()

    flat = slice(*TRAIL_CARVE_FLAT_ROWS)
    np.testing.assert_array_equal(without_spurs.heights[flat], result.heights[flat])
    assert bool(np.any(without_spurs.heights != result.heights)) is True


def test_trail_carver_paints_the_whole_trail_and_each_spur_with_the_trail_surface() -> None:
    result = carve()

    areas = {area.name: area for area in result.areas}
    on_trail = paths().trail.astype(int)
    on_spur = spur_points(Viewpoint(*TRAIL_CARVE_VIEWPOINT).fence_offset).astype(int)

    assert ["trail", "test_viewpoint_spur"] == [area.name for area in result.areas]
    assert {"LooseDirt"} == {area.surface for area in result.areas}
    assert bool(np.all(areas["trail"].mask[on_trail[:, 1], on_trail[:, 0]])) is True
    assert bool(np.all(areas["test_viewpoint_spur"].mask[on_spur[:, 1], on_spur[:, 0]])) is True


def test_trail_carver_paints_as_wide_as_the_carve_flat_and_stops_at_the_fence() -> None:
    result = carve()

    areas = {area.name: area.mask for area in result.areas}
    rim_x, rim_y = (int(value) for value in TRAIL_CARVE_RIM_POINT)

    trail_row = int(TRAIL_CARVE_TRAIL_ROW)
    spur_end = rim_y - int(Viewpoint(*TRAIL_CARVE_VIEWPOINT).fence_offset)
    assert [True, False, True, False, True, False] == [
        bool(areas["trail"][trail_row + 1, 10]),
        bool(areas["trail"][trail_row + 2, 10]),
        bool(areas["test_viewpoint_spur"][spur_end + 1, rim_x]),
        bool(areas["test_viewpoint_spur"][spur_end + 2, rim_x]),
        bool(areas["test_viewpoint_spur"][rim_y - 8, rim_x + 1]),
        bool(areas["test_viewpoint_spur"][rim_y - 8, rim_x + 2]),
    ]


def test_trail_carver_leaves_ground_beyond_the_blend_and_the_input_heights_alone() -> None:
    heights = sloped_heights()

    result = TrailCarver(forest(), TRAIL_CARVE_CROSSFALL, 1.0).carve(heights, paths(), (), no_cells(), no_cells())

    np.testing.assert_array_equal(sloped_heights(), heights)
    np.testing.assert_array_equal(sloped_heights()[0], result.heights[0])


def test_trail_carver_does_not_reshape_road_footprints() -> None:
    footprints = no_cells()
    footprints[:, 10:13] = True

    result = carve(footprints=footprints)

    np.testing.assert_array_equal(sloped_heights()[footprints], result.heights[footprints])


def test_trail_carver_stops_a_spur_at_the_berm_and_still_paints_over_it() -> None:
    berms = no_cells()
    first, last = TRAIL_CARVE_BERM_ROWS
    berms[first:last, :] = True

    result = carve(berms=berms)

    rim_x = int(TRAIL_CARVE_RIM_POINT[0])
    np.testing.assert_array_equal(sloped_heights()[first + 3 :, rim_x], result.heights[first + 3 :, rim_x])
    np.testing.assert_array_equal(sloped_heights()[berms], result.heights[berms])
    assert bool(result.areas[1].mask[first, rim_x]) is True


def test_trail_carver_carves_no_spur_that_starts_on_a_berm() -> None:
    berms = no_cells()
    berms[int(TRAIL_CARVE_TRAIL_ROW) :, :] = True

    result = carve(berms=berms)

    np.testing.assert_array_equal(sloped_heights()[berms], result.heights[berms])
    assert ["trail", "test_viewpoint_spur"] == [area.name for area in result.areas]
