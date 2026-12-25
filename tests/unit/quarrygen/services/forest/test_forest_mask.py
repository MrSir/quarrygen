from typing import cast

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import UPPER_FACE_INDEX
from quarrygen.services.forest.forest_mask import (
    ForestMask,
    ForestPathBuilder,
    ForestPaths,
    TrailBuilder,
    ViewpointBuilder,
    ViewpointGeometry,
    nearest_point,
)
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.mask_distance import MaskDistance
from quarrygen.services.layout.quarry_layout import Forest, Trail, Viewpoint
from quarrygen.services.roads.road import Road
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.build import NEAREST_POINTS, RIM_ROAD_SQUARE
from tests.constants.forest import (
    FOREST_BAND_ROAD_COLUMNS,
    FOREST_BAND_ROAD_WIDTH,
    FOREST_BAND_ROW,
    FOREST_BAND_TRAIL_COLUMNS,
    FOREST_GRID_SHAPE,
    FOREST_MASK_CELLS,
    FOREST_NARROW_BAND,
    FOREST_RIM_OFFSET,
    FOREST_RIM_POINT,
    FOREST_ROAD_COLUMN,
    FOREST_TEST,
    FOREST_TRAIL_X,
)
from tests.constants.geometry import BENT_PATH

VIEWPOINT = Viewpoint(*FOREST_TEST[3])
FOREST = Forest(FOREST_TEST[0], FOREST_TEST[1], Trail(*FOREST_TEST[2]), (VIEWPOINT,))
NARROW_FOREST = Forest(FOREST.road_clearance, FOREST_NARROW_BAND, FOREST.trail, FOREST.viewpoints)


def trail() -> FloatArray:
    return np.array([[FOREST_TRAIL_X, 0.0], [FOREST_TRAIL_X, FOREST_GRID_SHAPE[0] - 1.0]])


def paths() -> ForestPaths:
    rim_point = np.asarray(FOREST_RIM_POINT)
    return ForestPaths(
        trail(),
        (ViewpointGeometry(VIEWPOINT, rim_point, np.array([FOREST_TRAIL_X, rim_point[1]]), np.zeros((2, 2))),),
    )


def forest_mask(forest: Forest = FOREST, roads: tuple[Road, ...] = ()) -> ForestMask:
    return ForestMask(forest, FOREST_RIM_OFFSET, MaskDistance(), GridWindows(FOREST_GRID_SHAPE), roads)


def band_road(mocker: pytest_mock.MockerFixture) -> Road:
    road = mocker.MagicMock()
    road.centreline = np.array([[float(FOREST_ROAD_COLUMN), 0.0], [float(FOREST_ROAD_COLUMN), 20.0]])
    road.width = FOREST_BAND_ROAD_WIDTH
    return cast(Road, road)


def signed_distances() -> FloatArray:
    columns = np.arange(FOREST_GRID_SHAPE[1], dtype=np.float64)
    return np.asarray(np.broadcast_to(columns - 10.0, FOREST_GRID_SHAPE), dtype=np.float64)


def road() -> BoolArray:
    blocked = np.zeros(FOREST_GRID_SHAPE, dtype=np.bool_)
    blocked[:, FOREST_ROAD_COLUMN] = True
    return blocked


def test_viewpoint_geometry_spur_runs_from_the_rim_point_to_the_trail_point() -> None:
    geometry = ViewpointGeometry(VIEWPOINT, np.array([1.0, 2.0]), np.array([3.0, 4.0]), np.zeros((2, 2)))

    np.testing.assert_allclose([[1.0, 2.0], [3.0, 4.0]], geometry.spur())


def test_viewpoint_geometry_rejects_a_trail_passing_through_its_rim_point() -> None:
    rim_point = np.asarray(FOREST_RIM_POINT)

    with pytest.raises(ValueError, match=f"viewpoint {VIEWPOINT.name}: the trail passes through its rim point"):
        ViewpointGeometry(VIEWPOINT, rim_point, rim_point.copy(), np.zeros((2, 2)))


@pytest.mark.parametrize(("point", "expected"), NEAREST_POINTS)
def test_nearest_point_is_the_closest_point_on_the_polyline(
    point: tuple[float, float], expected: tuple[float, float]
) -> None:
    np.testing.assert_allclose(expected, nearest_point(np.asarray(BENT_PATH), np.asarray(point)))


def test_trail_builder_joins_each_end_of_the_trail_to_the_nearest_rim_road_point(
    mocker: pytest_mock.MockerFixture,
) -> None:
    road_paths = mocker.MagicMock()

    result = TrailBuilder(np.asarray(RIM_ROAD_SQUARE), road_paths).build(
        Trail(1.5, 1.5, ((50.0, -20.0), (150.0, 50.0)), "LooseDirt", 0.15, 1.5)
    )

    (joined,) = road_paths.polyline.call_args.args
    np.testing.assert_allclose([[50.0, 0.0], [50.0, -20.0], [150.0, 50.0], [100.0, 50.0]], joined)
    assert road_paths.polyline.return_value == result


def test_viewpoint_builder_puts_the_rim_point_mid_way_along_the_upper_face_top(
    mocker: pytest_mock.MockerFixture,
) -> None:
    top_edge = mocker.MagicMock()
    top_edge.section.return_value.middle.return_value = np.asarray(FOREST_RIM_POINT)

    result = ViewpointBuilder(top_edge).build(VIEWPOINT, trail())

    top_edge.section.assert_called_once_with(VIEWPOINT.angle_degrees, UPPER_FACE_INDEX, VIEWPOINT.fence_length)
    np.testing.assert_allclose(FOREST_RIM_POINT, result.rim_point)
    assert VIEWPOINT == result.viewpoint


def test_viewpoint_builder_lays_the_fence_the_offset_behind_the_upper_face_top(
    mocker: pytest_mock.MockerFixture,
) -> None:
    top_edge = mocker.MagicMock()
    top_edge.section.return_value.middle.return_value = np.asarray(FOREST_RIM_POINT)

    result = ViewpointBuilder(top_edge).build(VIEWPOINT, trail())

    top_edge.section_behind.assert_called_once_with(
        VIEWPOINT.angle_degrees, UPPER_FACE_INDEX, VIEWPOINT.fence_length, VIEWPOINT.fence_offset
    )
    assert top_edge.section_behind.return_value.polyline.return_value == result.fence


def test_viewpoint_builder_joins_the_rim_point_to_the_nearest_trail_point(mocker: pytest_mock.MockerFixture) -> None:
    top_edge = mocker.MagicMock()
    top_edge.section.return_value.middle.return_value = np.asarray(FOREST_RIM_POINT)

    result = ViewpointBuilder(top_edge).build(VIEWPOINT, trail())

    np.testing.assert_allclose([FOREST_TRAIL_X, FOREST_RIM_POINT[1]], result.trail_point)


def test_forest_path_builder_builds_the_trail_then_each_viewpoint_on_it(mocker: pytest_mock.MockerFixture) -> None:
    trails = mocker.MagicMock()
    viewpoints = mocker.MagicMock()
    viewpoints.build.side_effect = lambda viewpoint, _: ("viewpoint", viewpoint.name)
    forest = Forest(
        FOREST.road_clearance,
        FOREST.band_width,
        FOREST.trail,
        (VIEWPOINT, Viewpoint("other", 10.0, 3.0, 10.0, 4.5, 6.0, 1.0)),
    )

    result = ForestPathBuilder(trails, viewpoints).build(forest)

    trails.build.assert_called_once_with(forest.trail)
    assert [mocker.call(viewpoint, trails.build.return_value) for viewpoint in forest.viewpoints] == (
        viewpoints.build.call_args_list
    )
    assert trails.build.return_value == result.trail
    assert (("viewpoint", VIEWPOINT.name), ("viewpoint", "other")) == result.viewpoints


@pytest.mark.parametrize(("row", "column", "expected"), FOREST_MASK_CELLS)
def test_forest_mask_evaluate_plants_the_belt_but_clears_roads_trail_and_viewpoints(
    row: int, column: int, expected: int
) -> None:
    result = forest_mask().evaluate(signed_distances(), road(), paths())

    assert (expected, np.dtype(np.uint8)) == (int(result[row, column]), result.dtype)


def test_forest_mask_evaluate_is_zero_everywhere_at_or_inside_the_rim_offset() -> None:
    distances = signed_distances()

    result = forest_mask().evaluate(distances, road(), paths())

    assert 0 == int(np.max(result[distances <= FOREST_RIM_OFFSET]))


def test_forest_mask_evaluate_plants_only_within_the_band_of_the_trail_and_the_roads(
    mocker: pytest_mock.MockerFixture,
) -> None:
    mask = forest_mask(NARROW_FOREST, (band_road(mocker),))

    result = mask.evaluate(signed_distances(), road(), paths())

    planted = [int(column) for column in np.flatnonzero(result[FOREST_BAND_ROW])]
    assert [*FOREST_BAND_TRAIL_COLUMNS, *FOREST_BAND_ROAD_COLUMNS] == planted


def test_forest_mask_evaluate_plants_nothing_when_the_band_has_no_trail_or_road_in_reach() -> None:
    far_trail = ForestPaths(np.array([[0.0, 0.0], [0.0, 1.0]]), ())
    mask = forest_mask(NARROW_FOREST)

    result = mask.evaluate(signed_distances(), road(), far_trail)

    assert 0 == int(np.max(result))


def test_forest_mask_band_reaches_the_trail_half_width_plus_the_band_width() -> None:
    result = forest_mask(NARROW_FOREST).band(FOREST_GRID_SHAPE, paths())

    reach = NARROW_FOREST.trail.width / 2.0 + FOREST_NARROW_BAND
    columns = np.flatnonzero(result[FOREST_BAND_ROW])
    assert (FOREST_TRAIL_X - reach, FOREST_TRAIL_X + reach) == (float(np.min(columns)), float(np.max(columns)))


def test_forest_mask_band_reaches_each_road_half_width_plus_the_band_width(mocker: pytest_mock.MockerFixture) -> None:
    result = forest_mask(NARROW_FOREST, (band_road(mocker),)).band(FOREST_GRID_SHAPE, paths())

    reach = FOREST_BAND_ROAD_WIDTH / 2.0 + FOREST_NARROW_BAND
    columns = np.flatnonzero(result[FOREST_BAND_ROW, FOREST_ROAD_COLUMN - 10 :]) + FOREST_ROAD_COLUMN - 10
    assert (FOREST_ROAD_COLUMN - reach, FOREST_ROAD_COLUMN + reach) == (float(np.min(columns)), float(np.max(columns)))


def test_forest_mask_band_covers_the_whole_grid_when_the_band_is_wider_than_the_grid() -> None:
    result = forest_mask(FOREST).band(FOREST_GRID_SHAPE, paths())

    assert bool(np.all(result)) is True


def test_forest_mask_corridor_covers_the_trail_the_spurs_and_the_clearings() -> None:
    result = forest_mask().corridor(FOREST_GRID_SHAPE, paths())

    assert [True, True, False, True, False, True, False] == [
        bool(result[0, 13]),
        bool(result[0, 17]),
        bool(result[0, 18]),
        bool(result[12, 20]),
        bool(result[13, 20]),
        bool(result[7, 25]),
        bool(result[6, 25]),
    ]


def test_forest_mask_near_marks_the_cells_within_reach_of_the_polyline() -> None:
    result = forest_mask().near(FOREST_GRID_SHAPE, np.array([[5.0, 5.0], [5.0, 5.0]]), 2.0)

    expected = np.zeros(FOREST_GRID_SHAPE, dtype=np.bool_)
    rows, columns = np.indices(FOREST_GRID_SHAPE)
    expected[np.hypot(rows - 5.0, columns - 5.0) <= 2.0] = True
    np.testing.assert_array_equal(expected, result)
