import dataclasses
import math

import numpy as np
import pytest

from quarrygen.constants import LANDSCAPE_MAX_FACE_SLOPE
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry, LaneLine, LaneSection
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import ClimbLane, LaneFace
from tests.constants.climbs import (
    LANE_BANK_SLOPE,
    LANE_LATERAL_WEIGHTS,
    LANE_LATERALS,
    LANE_LINE_DIRECTION,
    LANE_LINE_ORIGIN,
    LANE_LINE_UPHILL_YAW,
    LANE_ORIGIN,
    LANE_PROFILE_HEIGHTS,
    LANE_PROFILE_SLOPE_DISTANCES,
    LANE_PROFILE_SLOPE_STATIONS,
    LANE_PROFILE_STATIONS,
    LANE_PROFILE_WEIGHTS,
    LANE_SECTION_HEIGHTS,
    LANE_SECTION_OUTSIDE,
    LANE_SECTION_SLOPE_DISTANCES,
    LANE_SECTION_STATIONS,
    LANE_SECTION_WEIGHTS,
    LANE_SECTIONS,
    LANE_TEST,
)
from tests.constants.layout import FLOAT_TOLERANCE

LANE = ClimbLane(LANE_TEST[0], LANE_TEST[1], (LaneFace(0, 0.0), LaneFace(1, 0.0)), *LANE_TEST[2:])


def line() -> LaneLine:
    return LaneLine(np.asarray(LANE_LINE_ORIGIN), np.asarray(LANE_LINE_DIRECTION))


def upper_section() -> LaneSection:
    return LaneSection(*LANE_SECTIONS[0])


def geometry() -> ClimbLaneGeometry:
    return ClimbLaneGeometry(
        LANE,
        LaneLine(np.asarray(LANE_ORIGIN), np.array([1.0, 0.0])),
        tuple(LaneSection(*section) for section in LANE_SECTIONS),
    )


def lane_points(stations: tuple[float, ...], lateral: float) -> FloatArray:
    return np.array([[LANE_ORIGIN[0] + station, LANE_ORIGIN[1] + lateral] for station in stations])


def test_lane_line_points_steps_from_the_origin_along_the_direction() -> None:
    np.testing.assert_allclose([[10.0, 20.0], [10.0, 17.5]], line().points(np.array([0.0, 2.5])))


def test_lane_line_points_keeps_the_station_grid_shape() -> None:
    assert (2, 3, 2) == line().points(np.zeros((2, 3))).shape


def test_lane_line_stations_projects_points_on_the_line() -> None:
    np.testing.assert_allclose([0.0, 5.0, -2.0], line().stations(np.array([[10.0, 20.0], [13.0, 15.0], [7.0, 22.0]])))


def test_lane_line_laterals_is_the_distance_either_side_of_the_line() -> None:
    np.testing.assert_allclose([0.0, 3.0, 3.0], line().laterals(np.array([[10.0, 20.0], [13.0, 15.0], [7.0, 22.0]])))


def test_lane_line_uphill_yaw_faces_against_the_inward_direction() -> None:
    assert LANE_LINE_UPHILL_YAW == pytest.approx(line().uphill_yaw_degrees())


def test_lane_section_heights_rise_at_the_grade_from_the_foot_to_the_top_height() -> None:
    np.testing.assert_allclose(LANE_SECTION_HEIGHTS, upper_section().heights(np.asarray(LANE_SECTION_STATIONS)))


def test_lane_section_outside_is_how_far_a_station_lies_past_the_run_out_or_the_foot() -> None:
    np.testing.assert_allclose(LANE_SECTION_OUTSIDE, upper_section().outside(np.asarray(LANE_SECTION_STATIONS)))


def test_lane_section_along_weights_taper_over_the_blend() -> None:
    np.testing.assert_allclose(
        LANE_SECTION_WEIGHTS, upper_section().along_weights(np.asarray(LANE_SECTION_STATIONS), LANE.blend)
    )


def test_lane_section_slope_distances_is_how_far_a_station_lies_past_the_top_or_the_foot() -> None:
    np.testing.assert_allclose(
        LANE_SECTION_SLOPE_DISTANCES, upper_section().slope_distances(np.asarray(LANE_SECTION_STATIONS))
    )


def test_lane_section_slope_distances_keeps_the_station_grid_shape() -> None:
    assert (2, 3) == upper_section().slope_distances(np.zeros((2, 3))).shape


def test_geometry_first_and_last_stations_span_every_section() -> None:
    assert (LANE_SECTIONS[0][0], LANE_SECTIONS[1][2]) == (geometry().first_station(), geometry().last_station())


def test_geometry_start_station_is_the_run_in_past_the_last_foot() -> None:
    assert LANE_SECTIONS[1][2] + LANE.run_in == geometry().start_station()


def test_geometry_top_station_is_the_highest_section_top() -> None:
    assert LANE_SECTIONS[0][1] == geometry().top_station()


def test_geometry_centreline_runs_from_the_first_station_to_the_start_past_a_margin() -> None:
    np.testing.assert_allclose(
        lane_points((LANE_SECTIONS[0][0] - 2.0, LANE_SECTIONS[1][2] + LANE.run_in + 2.0), 0.0),
        geometry().centreline(2.0),
    )


def test_geometry_profile_takes_each_point_from_its_nearest_section() -> None:
    profile = geometry().profile(lane_points(LANE_PROFILE_STATIONS, 0.0))

    np.testing.assert_allclose(LANE_PROFILE_HEIGHTS, profile.heights)
    np.testing.assert_allclose(LANE_PROFILE_WEIGHTS, profile.weights, atol=FLOAT_TOLERANCE)


def test_geometry_profile_takes_each_slope_distance_from_the_nearest_section() -> None:
    profile = geometry().profile(lane_points(LANE_PROFILE_SLOPE_STATIONS, 0.0))

    np.testing.assert_allclose(LANE_PROFILE_SLOPE_DISTANCES, profile.slope_distances)


def test_geometry_profile_slope_distances_do_not_depend_on_the_lateral_offset() -> None:
    profile = geometry().profile(lane_points(LANE_PROFILE_SLOPE_STATIONS, LANE.width))

    np.testing.assert_allclose(LANE_PROFILE_SLOPE_DISTANCES, profile.slope_distances)


def test_geometry_profile_weights_taper_sideways_past_half_the_width() -> None:
    points = np.array([lane_points((5.0,), lateral)[0] for lateral in LANE_LATERALS])

    np.testing.assert_allclose(LANE_LATERAL_WEIGHTS, geometry().profile(points).weights, atol=FLOAT_TOLERANCE)


def test_geometry_lateral_weights_taper_over_the_blend_past_half_the_width() -> None:
    points = np.array([lane_points((5.0,), -lateral)[0] for lateral in LANE_LATERALS])

    np.testing.assert_allclose(LANE_LATERAL_WEIGHTS, geometry().lateral_weights(points), atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize(
    ("station", "lateral", "margin", "expected"),
    [
        (5.0, 0.0, 0.0, True),
        (5.0, 4.0, 0.0, True),
        (5.0, 4.5, 0.0, False),
        (12.0, 0.0, 0.0, False),
        (-6.0, 0.0, 0.0, True),
        (40.0, -4.0, 0.0, True),
        (41.0, 0.0, 0.0, False),
        (12.0, 0.0, 4.0, True),
        (5.0, 8.0, 4.0, True),
        (5.0, 8.5, 4.0, False),
        (45.0, 0.0, 4.0, False),
    ],
)
def test_geometry_footprint_is_the_width_strip_from_the_run_out_to_each_foot(
    station: float, lateral: float, margin: float, expected: bool
) -> None:
    assert [expected] == geometry().footprint(lane_points((station,), lateral), margin).tolist()


def banked_geometry(bank_slope: float | None) -> ClimbLaneGeometry:
    return dataclasses.replace(geometry(), lane=dataclasses.replace(LANE, bank_slope=bank_slope))


@pytest.mark.parametrize(
    ("ground", "rise"), [((2.0, 17.0), 15.0), ((5.0, 9.0), 15.0), ((0.0, 0.0), 17.0), ((40.0, 40.0), 38.0)]
)
def test_geometry_bank_reach_is_the_run_down_the_whole_relief_of_the_ground_and_the_lane(
    ground: tuple[float, float], rise: float
) -> None:
    assert rise / LANE_BANK_SLOPE == pytest.approx(banked_geometry(LANE_BANK_SLOPE).bank_reach(np.array(ground)))


def test_geometry_bank_reach_is_zero_without_a_bank() -> None:
    assert 0.0 == banked_geometry(None).bank_reach(np.array([0.0, 40.0]))


def test_geometry_bank_heights_fall_at_the_bank_slope_beside_and_steeply_past_the_foot() -> None:
    foot, half_width = LANE_SECTIONS[1][2], LANE.width / 2.0
    points = np.concatenate([
        lane_points((foot, foot + 2.0), 0.0),
        lane_points((foot,), half_width + 3.0),
        lane_points((foot + 2.0,), half_width + 3.0),
    ])
    along, beside = 2.0 * LANDSCAPE_MAX_FACE_SLOPE, 3.0 * LANE_BANK_SLOPE
    drops = [0.0, along, beside, math.hypot(along, beside)]

    np.testing.assert_allclose(
        [LANE_SECTIONS[1][4] - drop for drop in drops],
        banked_geometry(LANE_BANK_SLOPE).bank_heights(points, LANE_BANK_SLOPE),
    )
