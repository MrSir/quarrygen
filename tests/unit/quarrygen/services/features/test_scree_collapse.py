from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import LOWER_FACE_INDEX, NORMAL_LINE_REACH
from quarrygen.services.features.scree_collapse import EdgeSection, FaceTopEdge, ScreeCollapseFeature
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import ScreeCollapse
from quarrygen.services.profile.terrace_profile import EdgeDepths
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.features import (
    FEATURE_FACE_SLOPE,
    FEATURE_FLOOR_HEIGHT,
    FEATURE_GRID_SHAPE,
    FEATURE_SHELF_HEIGHT,
    SCREE_CENTRE_INDEX,
    SCREE_EDGE,
    SCREE_EDGE_Y,
    SCREE_LATERAL_EXCESS,
    SCREE_LINE_COUNT,
    SCREE_MIDDLE_COLUMN,
    SCREE_MIDDLE_POINT,
    SCREE_SECTION,
    SCREE_SECTION_INDICES,
    SCREE_SECTION_SPACING,
    SCREE_SETBACK,
    SCREE_SIDE_COLUMNS,
    SCREE_SLOPE_TOLERANCE,
    SCREE_STATIONS,
    SCREE_STRAIGHT_EDGE,
    SCREE_TEST,
)
from tests.constants.layout import FLOAT_TOLERANCE

SCREE = ScreeCollapse(*SCREE_TEST)
SCREE_ANGLE = 12.0


def section() -> EdgeSection:
    return EdgeSection(np.asarray(SCREE_EDGE), *SCREE_SECTION)


def grid() -> FloatArray:
    rows, columns = FEATURE_GRID_SHAPE
    return vertex_grid(columns - 1.0, rows - 1.0, 1.0)


def lower_depths(points: FloatArray) -> FloatArray:
    return np.asarray(SCREE_EDGE_Y - points[..., 1], dtype=np.float64)


def straight_face(points: FloatArray) -> EdgeDepths:
    return EdgeDepths(lower_depths(points) + SCREE_EDGE_Y, lower_depths(points))


def bare_face() -> FloatArray:
    falling = FEATURE_SHELF_HEIGHT - FEATURE_FACE_SLOPE * np.maximum(lower_depths(grid()), 0.0)
    return np.asarray(np.maximum(falling, FEATURE_FLOOR_HEIGHT), dtype=np.float64)


def feature(mocker: pytest_mock.MockerFixture) -> tuple[ScreeCollapseFeature, Any]:
    edges = mocker.MagicMock()
    edges.edge_depths.side_effect = straight_face
    return (
        ScreeCollapseFeature(SCREE, section(), edges, FEATURE_FLOOR_HEIGHT, GridWindows(FEATURE_GRID_SHAPE)),
        edges,
    )


def collapsed_column() -> FloatArray:
    depths = lower_depths(grid()[:, SCREE_MIDDLE_COLUMN])
    talus = FEATURE_SHELF_HEIGHT - SCREE.slope * np.maximum(depths, 0.0)
    return np.asarray(np.maximum(talus, FEATURE_FLOOR_HEIGHT), dtype=np.float64)


def steepest_step(column: FloatArray) -> float:
    return float(np.max(np.abs(np.diff(column))))


def top_edge(mocker: pytest_mock.MockerFixture) -> tuple[FaceTopEdge, dict[str, Any]]:
    parts = {name: mocker.MagicMock() for name in ("edges", "lines", "search", "paths")}
    parts["lines"].count = SCREE_LINE_COUNT
    parts["lines"].index_at_angle.return_value = SCREE_CENTRE_INDEX
    parts["lines"].points.return_value = np.array([SCREE_MIDDLE_POINT])
    parts["search"].solve.return_value = np.arange(len(SCREE_SECTION_INDICES), dtype=np.float64)
    parts["paths"].open.return_value = np.asarray(SCREE_STRAIGHT_EDGE)
    edge = FaceTopEdge(
        parts["edges"],
        np.zeros(2),
        parts["lines"],
        parts["search"],
        parts["paths"],
        SCREE_SECTION_SPACING,
    )
    return edge, parts


def test_edge_section_polyline_is_the_edge_between_its_stations() -> None:
    np.testing.assert_allclose(
        [[SCREE_SECTION[0], SCREE_EDGE_Y], [SCREE_SECTION[1], SCREE_EDGE_Y]], section().polyline()
    )


def test_edge_section_lateral_excess_is_how_far_a_station_lies_outside_the_section() -> None:
    np.testing.assert_allclose(SCREE_LATERAL_EXCESS, section().lateral_excess(np.asarray(SCREE_STATIONS)))


def test_edge_section_near_marks_points_within_reach_of_the_section() -> None:
    points = np.array([[30.0, SCREE_EDGE_Y + 3.0], [30.0, SCREE_EDGE_Y + 3.5], [20.0, SCREE_EDGE_Y], [37.0, 18.0]])

    result = section().near(points, 3.0)

    np.testing.assert_array_equal([True, False, False, True], result)


def test_edge_section_middle_is_the_edge_point_halfway_between_its_stations() -> None:
    np.testing.assert_allclose([sum(SCREE_SECTION) / 2.0, SCREE_EDGE_Y], section().middle())


def test_face_top_edge_section_behind_searches_for_the_line_the_setback_behind_the_top(
    mocker: pytest_mock.MockerFixture,
) -> None:
    edge, parts = top_edge(mocker)
    points = np.ones((3, 2))
    parts["edges"].edge_depths.return_value.face.return_value = np.array([1.0, 2.0, 3.0])

    edge.section_behind(SCREE_ANGLE, LOWER_FACE_INDEX, SCREE.top_width, SCREE_SETBACK)
    found = parts["search"].solve.call_args.args[0](points)

    parts["edges"].edge_depths.assert_called_once_with(points)
    parts["edges"].edge_depths.return_value.face.assert_called_once_with(LOWER_FACE_INDEX)
    np.testing.assert_allclose(np.array([1.0, 2.0, 3.0]) + SCREE_SETBACK, found)


def test_face_top_edge_section_behind_centres_the_length_on_the_found_line(mocker: pytest_mock.MockerFixture) -> None:
    edge, parts = top_edge(mocker)

    result = edge.section_behind(SCREE_ANGLE, LOWER_FACE_INDEX, SCREE.top_width, SCREE_SETBACK)

    _, indices, lowest, highest = parts["search"].solve.call_args.args
    np.testing.assert_array_equal(SCREE_SECTION_INDICES, indices)
    np.testing.assert_allclose(
        [
            np.full(len(SCREE_SECTION_INDICES), -NORMAL_LINE_REACH),
            np.full(len(SCREE_SECTION_INDICES), NORMAL_LINE_REACH),
        ],
        [lowest, highest],
    )
    np.testing.assert_allclose(SCREE_STRAIGHT_EDGE, result.edge)
    np.testing.assert_allclose(
        [SCREE_MIDDLE_POINT[0] - SCREE.top_width / 2.0, SCREE_MIDDLE_POINT[0] + SCREE.top_width / 2.0],
        [result.start, result.end],
    )


def test_face_top_edge_section_centres_the_length_on_the_edge_point_nearest_the_angle(
    mocker: pytest_mock.MockerFixture,
) -> None:
    edge, parts = top_edge(mocker)

    result = edge.section(SCREE_ANGLE, LOWER_FACE_INDEX, SCREE.top_width)

    np.testing.assert_allclose(SCREE_STRAIGHT_EDGE, result.edge)
    np.testing.assert_allclose(
        [SCREE_MIDDLE_POINT[0] - SCREE.top_width / 2.0, SCREE_MIDDLE_POINT[0] + SCREE.top_width / 2.0],
        [result.start, result.end],
    )


def test_face_top_edge_section_searches_the_normal_lines_either_side_of_the_angle(
    mocker: pytest_mock.MockerFixture,
) -> None:
    edge, parts = top_edge(mocker)

    edge.section(SCREE_ANGLE, LOWER_FACE_INDEX, SCREE.top_width)

    angle, centre = parts["lines"].index_at_angle.call_args.args
    assert SCREE_ANGLE == angle
    np.testing.assert_allclose(np.zeros(2), centre)
    _, indices, lowest, highest = parts["search"].solve.call_args.args
    np.testing.assert_array_equal(SCREE_SECTION_INDICES, indices)
    np.testing.assert_allclose(
        [
            np.full(len(SCREE_SECTION_INDICES), -NORMAL_LINE_REACH),
            np.full(len(SCREE_SECTION_INDICES), NORMAL_LINE_REACH),
        ],
        [lowest, highest],
    )


def test_face_top_edge_section_searches_for_the_top_of_the_chosen_face(mocker: pytest_mock.MockerFixture) -> None:
    edge, parts = top_edge(mocker)
    points = np.ones((3, 2))

    edge.section(SCREE_ANGLE, LOWER_FACE_INDEX, SCREE.top_width)
    found = parts["search"].solve.call_args.args[0](points)

    parts["edges"].edge_depths.assert_called_once_with(points)
    parts["edges"].edge_depths.return_value.face.assert_called_once_with(LOWER_FACE_INDEX)
    assert parts["edges"].edge_depths.return_value.face.return_value == found


def test_face_top_edge_section_lays_the_edge_through_the_found_offsets(mocker: pytest_mock.MockerFixture) -> None:
    edge, parts = top_edge(mocker)
    offsets = parts["search"].solve.return_value
    middle = len(SCREE_SECTION_INDICES) // 2

    edge.section(SCREE_ANGLE, LOWER_FACE_INDEX, SCREE.top_width)

    open_indices, open_offsets = parts["paths"].open.call_args.args
    point_indices, point_offsets = parts["lines"].points.call_args.args
    np.testing.assert_array_equal(SCREE_SECTION_INDICES, open_indices)
    np.testing.assert_allclose(offsets, open_offsets)
    np.testing.assert_array_equal([SCREE_SECTION_INDICES[middle]], point_indices)
    np.testing.assert_allclose([offsets[middle]], point_offsets)


def test_surface_falls_at_the_slope_from_the_top_down_to_the_bottom(mocker: pytest_mock.MockerFixture) -> None:
    depths = np.array([-1.0, 0.0, 4.0, 40.0])

    result = feature(mocker)[0].surface(np.full(4, FEATURE_SHELF_HEIGHT), depths)

    np.testing.assert_allclose(
        [FEATURE_SHELF_HEIGHT, FEATURE_SHELF_HEIGHT, FEATURE_SHELF_HEIGHT - 4.0 * SCREE.slope, FEATURE_FLOOR_HEIGHT],
        result,
    )


def test_weights_are_one_inside_the_section_and_fan_out_with_depth(mocker: pytest_mock.MockerFixture) -> None:
    depth = 4.0
    fan = SCREE.blend + SCREE.fan_spread * depth
    start = SCREE_SECTION[0]
    stations = np.array([30.0, 30.0, start - fan / 2.0, start - fan, SCREE_SECTION[1] + fan / 2.0])
    depths = np.array([depth, 0.0, depth, depth, depth])

    result = feature(mocker)[0].weights(stations, depths)

    np.testing.assert_allclose([1.0, 0.0, 0.5, 0.0, 0.5], result, atol=FLOAT_TOLERANCE)


def test_apply_replaces_the_face_with_the_scree_slope_down_the_middle(mocker: pytest_mock.MockerFixture) -> None:
    result = feature(mocker)[0].apply(bare_face())

    np.testing.assert_allclose(collapsed_column(), result.heights[:, SCREE_MIDDLE_COLUMN], atol=FLOAT_TOLERANCE)


def test_apply_scree_is_gentler_than_the_face_either_side(mocker: pytest_mock.MockerFixture) -> None:
    heights = feature(mocker)[0].apply(bare_face()).heights

    sides = [steepest_step(heights[:, column]) for column in SCREE_SIDE_COLUMNS]

    assert steepest_step(heights[:, SCREE_MIDDLE_COLUMN]) == pytest.approx(SCREE.slope, abs=SCREE_SLOPE_TOLERANCE)
    assert bool(steepest_step(heights[:, SCREE_MIDDLE_COLUMN]) < min(sides)) is True


def test_apply_leaves_the_face_either_side_and_the_shelf_unchanged(mocker: pytest_mock.MockerFixture) -> None:
    heights = feature(mocker)[0].apply(bare_face()).heights
    on_shelf = lower_depths(grid()) <= 0.0

    np.testing.assert_allclose(bare_face()[:, SCREE_SIDE_COLUMNS], heights[:, SCREE_SIDE_COLUMNS], atol=FLOAT_TOLERANCE)
    np.testing.assert_allclose(bare_face()[on_shelf], heights[on_shelf], atol=FLOAT_TOLERANCE)


def test_apply_returns_the_scree_area_down_the_collapse(mocker: pytest_mock.MockerFixture) -> None:
    result = feature(mocker)[0].apply(bare_face())
    depths = lower_depths(grid()[:, SCREE_MIDDLE_COLUMN])
    run = (FEATURE_SHELF_HEIGHT - FEATURE_FLOOR_HEIGHT) / SCREE.slope

    assert [("scree_collapse", SCREE.surface)] == [(area.name, area.surface) for area in result.areas]
    np.testing.assert_array_equal((depths > 0.0) & (depths < run), result.areas[0].mask[:, SCREE_MIDDLE_COLUMN])
    assert bool(np.any(result.areas[0].mask[:, SCREE_SIDE_COLUMNS])) is False


def test_apply_measures_the_edge_depths_of_every_window_point(mocker: pytest_mock.MockerFixture) -> None:
    scree, edges = feature(mocker)

    scree.apply(bare_face())

    assert (*FEATURE_GRID_SHAPE, 2) == edges.edge_depths.call_args.args[0].shape


def test_apply_leaves_the_given_heights_unchanged(mocker: pytest_mock.MockerFixture) -> None:
    heights = bare_face()

    feature(mocker)[0].apply(heights)

    np.testing.assert_allclose(bare_face(), heights)
