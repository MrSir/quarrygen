import math
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import Ramp
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.ramp_builder import RampBuilder, RampRoads, RampSpec
from quarrygen.services.roads.ring_roads import RingRoad
from quarrygen.services.roads.road import FixedGrade, Road
from quarrygen.services.roads.road_paths import RoadPaths
from tests.constants.layout import CIRCLE_CENTRE, CIRCLE_RADIUS, FLOAT_TOLERANCE
from tests.constants.roads import (
    RAMP_FACE_DEPTHS,
    RAMP_FACE_HEIGHTS,
    RAMP_HEIGHT_TOLERANCE,
    RAMP_POSITION_TOLERANCE,
    RAMP_TERRACE_COORDINATES,
    RAMP_TERRACE_DEPTHS,
    ROAD_CIRCLE_VERTEX_COUNT,
    ROAD_LINK_LENGTH,
    ROAD_SURFACES,
)
from tests.constants.terrain import SHELF_MIDDLE_DEPTH

RAMP_WIDTH = 10.0
RAMP_GRADE = 0.09
RAMP_START_ANGLE = -80.0
RIM_OFFSET = 18.0
TOP_HEIGHT = RAMP_FACE_HEIGHTS[0]
TOE_HEIGHT = RAMP_FACE_HEIGHTS[1]


def circle() -> FloatArray:
    angles = np.linspace(0.0, 2.0 * np.pi, ROAD_CIRCLE_VERTEX_COUNT + 1)
    angles[-1] = 0.0
    return np.column_stack(
        (CIRCLE_CENTRE[0] + CIRCLE_RADIUS * np.cos(angles), CIRCLE_CENTRE[1] + CIRCLE_RADIUS * np.sin(angles)),
    )


def depths(points: FloatArray) -> FloatArray:
    return np.asarray(CIRCLE_RADIUS - np.linalg.norm(points - np.asarray(CIRCLE_CENTRE), axis=-1), dtype=np.float64)


def angles_of(points: FloatArray) -> FloatArray:
    offsets = points - np.asarray(CIRCLE_CENTRE)
    return np.asarray(np.degrees(np.arctan2(offsets[..., 1], offsets[..., 0])), dtype=np.float64)


def radial_terrain(mocker: pytest_mock.MockerFixture) -> Any:
    terrain = mocker.MagicMock()
    terrain.pit_centre = np.asarray(CIRCLE_CENTRE)
    terrain.evaluate.side_effect = lambda points: np.interp(depths(points), RAMP_FACE_DEPTHS, RAMP_FACE_HEIGHTS)
    terrain.terrace_coordinate.side_effect = lambda points: np.interp(
        depths(points), RAMP_TERRACE_DEPTHS, RAMP_TERRACE_COORDINATES
    )
    return terrain


def ring_road(lines: NormalLines, paths: RoadPaths, offset: float, height: float) -> RingRoad:
    offsets = np.full(lines.count, offset)
    return RingRoad(
        Road("ring", ROAD_SURFACES[0], paths.ring(offsets), RAMP_WIDTH, FixedGrade(height, height)), offsets
    )


def build(
    mocker: pytest_mock.MockerFixture,
    face_offset: float = 0.0,
    clockwise: bool = True,
    grade: float = RAMP_GRADE,
    with_foot: bool = True,
) -> RampRoads:
    lines = NormalLines(circle())
    paths = RoadPaths(lines)
    spec = RampSpec(
        "down",
        Ramp(RAMP_WIDTH, grade, RAMP_START_ANGLE, clockwise, face_offset),
        0,
        ROAD_SURFACES[1],
        ROAD_SURFACES[0],
        ROAD_LINK_LENGTH,
    )
    builder = RampBuilder(radial_terrain(mocker), lines, NormalLineSearch(lines), paths)
    foot = ring_road(lines, paths, SHELF_MIDDLE_DEPTH, TOE_HEIGHT) if with_foot else None
    return builder.build(spec, ring_road(lines, paths, -RIM_OFFSET, TOP_HEIGHT), foot)


def test_build_ramp_runs_from_the_face_top_to_the_toe(mocker: pytest_mock.MockerFixture) -> None:
    heights = build(mocker).ramp.heights()

    np.testing.assert_allclose([TOP_HEIGHT, TOE_HEIGHT], [heights[0], heights[-1]], atol=RAMP_HEIGHT_TOLERANCE)


def test_build_ramp_falls_at_the_grade_all_the_way(mocker: pytest_mock.MockerFixture) -> None:
    ramp = build(mocker).ramp

    grades = -np.diff(ramp.heights()) / np.diff(ramp.stations())

    np.testing.assert_allclose(np.full_like(grades, RAMP_GRADE), grades)


def test_build_ramp_length_is_the_drop_over_the_grade(mocker: pytest_mock.MockerFixture) -> None:
    ramp = build(mocker).ramp

    assert (TOP_HEIGHT - TOE_HEIGHT) / RAMP_GRADE == pytest.approx(ramp.length(), rel=RAMP_HEIGHT_TOLERANCE)


@pytest.mark.parametrize("face_offset", [0.0, 3.0, -3.0])
def test_build_ramp_lies_on_the_face_moved_out_by_the_face_offset(
    face_offset: float,
    mocker: pytest_mock.MockerFixture,
) -> None:
    ramp = build(mocker, face_offset).ramp
    stations = ramp.stations()
    middle = (stations > ramp.width) & (stations < ramp.length() - ramp.width)
    face_depths = (
        (TOP_HEIGHT - ramp.heights()[middle]) * (RAMP_FACE_DEPTHS[1] - RAMP_FACE_DEPTHS[0]) / (TOP_HEIGHT - TOE_HEIGHT)
    )

    np.testing.assert_allclose(face_depths - face_offset, depths(ramp.centreline[middle]), atol=RAMP_POSITION_TOLERANCE)


@pytest.mark.parametrize("clockwise", [True, False])
def test_build_ramp_starts_at_the_start_angle_and_runs_in_the_direction(
    clockwise: bool,
    mocker: pytest_mock.MockerFixture,
) -> None:
    centreline = build(mocker, clockwise=clockwise).ramp.centreline
    start, end = centreline[[0, -1]] - np.asarray(CIRCLE_CENTRE)

    assert [RAMP_START_ANGLE, clockwise] == [
        pytest.approx(float(angles_of(centreline[0])), abs=RAMP_POSITION_TOLERANCE),
        bool(start[0] * end[1] - start[1] * end[0] < 0.0),
    ]


def test_build_ramp_name_surface_and_width(mocker: pytest_mock.MockerFixture) -> None:
    ramp = build(mocker).ramp

    assert ("down", ROAD_SURFACES[1], RAMP_WIDTH) == (ramp.name, ramp.surface, ramp.width)


def test_build_top_link_slides_from_the_top_road_onto_the_ramp_start(mocker: pytest_mock.MockerFixture) -> None:
    roads = build(mocker)
    link = roads.top_link

    np.testing.assert_allclose(roads.ramp.centreline[0], link.centreline[-1], atol=FLOAT_TOLERANCE)
    assert -RIM_OFFSET == pytest.approx(float(depths(link.centreline[0])), abs=RAMP_POSITION_TOLERANCE)


def test_build_top_link_joins_the_top_road_height_to_the_ramp_start(mocker: pytest_mock.MockerFixture) -> None:
    roads = build(mocker)
    heights = roads.top_link.heights()

    np.testing.assert_allclose([TOP_HEIGHT, roads.ramp.heights()[0]], [heights[0], heights[-1]])


def test_build_top_link_runs_the_link_length_before_the_ramp(mocker: pytest_mock.MockerFixture) -> None:
    roads = build(mocker)
    gap = math.radians(abs(float(angles_of(roads.top_link.centreline[0]) - angles_of(roads.ramp.centreline[0]))))

    assert ROAD_LINK_LENGTH == pytest.approx(gap * CIRCLE_RADIUS, abs=RAMP_POSITION_TOLERANCE)


def test_build_top_link_name_surface_and_width(mocker: pytest_mock.MockerFixture) -> None:
    link = build(mocker).top_link

    assert ("down_top_link", ROAD_SURFACES[0], RAMP_WIDTH) == (link.name, link.surface, link.width)


def test_build_foot_link_slides_from_the_ramp_end_onto_the_foot_road(mocker: pytest_mock.MockerFixture) -> None:
    roads = build(mocker)
    link = roads.foot_link
    assert link is not None

    np.testing.assert_allclose(roads.ramp.centreline[-1], link.centreline[0], atol=FLOAT_TOLERANCE)
    assert SHELF_MIDDLE_DEPTH == pytest.approx(float(depths(link.centreline[-1])), abs=RAMP_POSITION_TOLERANCE)


def test_build_foot_link_joins_the_ramp_end_to_the_foot_road_height(mocker: pytest_mock.MockerFixture) -> None:
    roads = build(mocker)
    link = roads.foot_link
    assert link is not None

    np.testing.assert_allclose([roads.ramp.heights()[-1], TOE_HEIGHT], link.heights()[[0, -1]])


def test_build_foot_link_name_surface_and_width(mocker: pytest_mock.MockerFixture) -> None:
    link = build(mocker).foot_link
    assert link is not None

    assert ("down_foot_link", ROAD_SURFACES[0], RAMP_WIDTH) == (link.name, link.surface, link.width)


def test_build_without_a_foot_road_has_no_foot_link(mocker: pytest_mock.MockerFixture) -> None:
    assert build(mocker, with_foot=False).foot_link is None


def test_build_rejects_a_ramp_longer_than_half_the_wall(mocker: pytest_mock.MockerFixture) -> None:
    with pytest.raises(ValueError, match="down: needs 1500.0 m of wall, the outline gives"):
        build(mocker, grade=0.01)
