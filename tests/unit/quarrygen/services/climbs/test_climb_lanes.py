import dataclasses
import math
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import CLIMB_LANE_SAMPLE_SPACING, NORMAL_LINE_REACH
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry, LaneLine, LaneSection
from quarrygen.services.climbs.climb_lanes import ClimbLaneFeature, ClimbLaneSurveyor, climb_lanes
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import ClimbLane, Climbs, LaneFace, QuarryLayout
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.climbs import (
    HIGH_SLOPE_BANKS,
    HIGH_SLOPE_GROUNDS,
    LANE_BANK_SLOPE,
    LANE_COORDINATE_SCALE,
    LANE_CREST_HILL_CASES,
    LANE_CREST_RADIUS,
    LANE_CREST_TOLERANCE,
    LANE_FACE_BOTTOMS,
    LANE_FAR_FOOT_OFFSET,
    LANE_GENTLE_HILL,
    LANE_GRID_SHAPE,
    LANE_HIGH_SECTION,
    LANE_ORIGIN,
    LANE_ROAD_EDGE_FACTOR_LIMIT,
    LANE_ROAD_EDGE_OFFSET,
    LANE_ROAD_EDGE_STATION,
    LANE_ROAD_FACTOR_SAMPLES,
    LANE_RUN_OUT_ROOMS,
    LANE_SECTIONS,
    LANE_STEEP_HILL_CASES,
    LANE_SURVEY_FACES,
    LANE_SURVEY_SPACING,
    LANE_TERRAIN_TOP,
    LANE_TEST,
)
from tests.constants.layout import FLOAT_TOLERANCE
from tests.whole_grid import WholeGridWindows

CLIMB_LANES = "quarrygen.services.climbs.climb_lanes"
SURVEY_LANE = ClimbLane(
    LANE_TEST[0],
    LANE_TEST[1],
    tuple(LaneFace(face, faces[0]) for face, faces in enumerate(LANE_SURVEY_FACES)),
    *LANE_TEST[2:],
)
PIT_CENTRE = np.array([5.0, 6.0])


def line_points(_: Any, offsets: FloatArray) -> FloatArray:
    return np.column_stack([offsets, np.zeros(len(offsets))])


def coordinates(points: FloatArray) -> FloatArray:
    return np.asarray(points[..., 0] / LANE_COORDINATE_SCALE, dtype=np.float64)


def coordinates_with_a_dip(points: FloatArray) -> FloatArray:
    return np.asarray(np.where(points[..., 0] > 50.0, 0.5, coordinates(points)), dtype=np.float64)


def surveyor(mocker: pytest_mock.MockerFixture) -> tuple[ClimbLaneSurveyor, dict[str, Any]]:
    parts = {name: mocker.MagicMock() for name in ("terrain", "lines")}
    parts["terrain"].pit_centre = PIT_CENTRE
    parts["terrain"].terrace_coordinate.side_effect = coordinates
    parts["terrain"].evaluate.side_effect = lambda points: LANE_TERRAIN_TOP - points[..., 0]
    parts["terrain"].face_bottom.side_effect = lambda face: LANE_FACE_BOTTOMS[face]
    parts["lines"].index_at_angle.return_value = 7
    parts["lines"].points.side_effect = line_points
    return ClimbLaneSurveyor(parts["terrain"], parts["lines"], LANE_SURVEY_SPACING), parts


def section_values(section: LaneSection) -> tuple[float, ...]:
    return (section.run_out_start, section.top, section.foot, section.top_height, section.bottom_height)


def geometry() -> ClimbLaneGeometry:
    lane = ClimbLane(LANE_TEST[0], LANE_TEST[1], (LaneFace(0, 0.0), LaneFace(1, 0.0)), *LANE_TEST[2:])
    return ClimbLaneGeometry(
        lane,
        LaneLine(np.asarray(LANE_ORIGIN), np.array([1.0, 0.0])),
        tuple(LaneSection(*section) for section in LANE_SECTIONS),
    )


def far_from_roads() -> FloatArray:
    return np.full(LANE_GRID_SHAPE, np.inf)


def grid_value(values: FloatArray, x: float, y: float) -> float:
    return float(values[round(y), round(x)])


def test_surveyor_line_starts_on_the_outline_at_the_angle_and_points_inward(
    mocker: pytest_mock.MockerFixture,
) -> None:
    lane_surveyor, parts = surveyor(mocker)

    result = lane_surveyor.line(SURVEY_LANE.angle_degrees)

    angle, centre = parts["lines"].index_at_angle.call_args.args
    assert SURVEY_LANE.angle_degrees == angle
    np.testing.assert_allclose(PIT_CENTRE, centre)
    assert [[7], [7]] == [call.args[0].tolist() for call in parts["lines"].points.call_args_list]
    np.testing.assert_allclose([[0.0], [1.0]], [call.args[1] for call in parts["lines"].points.call_args_list])
    np.testing.assert_allclose([[0.0, 0.0], [1.0, 0.0]], [result.origin, result.direction])


def test_surveyor_survey_finds_each_face_section_in_order(mocker: pytest_mock.MockerFixture) -> None:
    lane_surveyor, _ = surveyor(mocker)

    result = lane_surveyor.survey(SURVEY_LANE)

    assert SURVEY_LANE == result.lane
    assert [face[1:] for face in LANE_SURVEY_FACES] == [
        pytest.approx(section_values(section)) for section in result.sections
    ]
    assert [SURVEY_LANE.grade, SURVEY_LANE.grade] == [section.grade for section in result.sections]


def test_surveyor_survey_samples_the_line_across_the_normal_line_reach(mocker: pytest_mock.MockerFixture) -> None:
    lane_surveyor, parts = surveyor(mocker)

    lane_surveyor.survey(SURVEY_LANE)

    sampled = parts["terrain"].terrace_coordinate.call_args.args[0]
    np.testing.assert_allclose(
        [-NORMAL_LINE_REACH, NORMAL_LINE_REACH, LANE_SURVEY_SPACING],
        [sampled[0, 0], sampled[-1, 0], sampled[1, 0] - sampled[0, 0]],
    )


def test_surveyor_survey_ignores_a_terrace_coordinate_that_falls_back_further_in(
    mocker: pytest_mock.MockerFixture,
) -> None:
    lane_surveyor, parts = surveyor(mocker)
    parts["terrain"].terrace_coordinate.side_effect = coordinates_with_a_dip

    result = lane_surveyor.survey(SURVEY_LANE)

    assert [face[1:] for face in LANE_SURVEY_FACES] == [
        pytest.approx(section_values(section)) for section in result.sections
    ]


def test_surveyor_section_takes_the_bottom_height_of_its_face(mocker: pytest_mock.MockerFixture) -> None:
    lane_surveyor, parts = surveyor(mocker)

    lane_surveyor.survey(dataclasses.replace(SURVEY_LANE, faces=SURVEY_LANE.faces[1:]))

    parts["terrain"].face_bottom.assert_called_once_with(1)


def test_surveyor_samples_every_half_metre_by_default(mocker: pytest_mock.MockerFixture) -> None:
    _, parts = surveyor(mocker)

    ClimbLaneSurveyor(parts["terrain"], parts["lines"]).survey(SURVEY_LANE)

    sampled = parts["terrain"].terrace_coordinate.call_args.args[0]
    assert CLIMB_LANE_SAMPLE_SPACING == pytest.approx(sampled[1, 0] - sampled[0, 0])


@pytest.mark.parametrize(("hill", "grade"), LANE_CREST_HILL_CASES)
def test_surveyor_starts_a_rounded_upper_crest_on_the_sloping_ground(
    hill: float, grade: float, mocker: pytest_mock.MockerFixture
) -> None:
    lane_surveyor, parts = surveyor(mocker)
    parts["terrain"].evaluate.side_effect = lambda points: LANE_TERRAIN_TOP - hill * points[..., 0]
    lane = dataclasses.replace(
        SURVEY_LANE, faces=SURVEY_LANE.faces[:1], grade=grade, crest_radius=LANE_CREST_RADIUS, foot_radius=0.0
    )

    section = lane_surveyor.survey(lane).sections[0]

    assert section.crest_start() < 0.0
    assert LANE_TERRAIN_TOP - hill * section.crest_start() == pytest.approx(
        section.top_height, abs=LANE_CREST_TOLERANCE
    )


def test_surveyor_section_takes_its_arcs_from_the_lane(mocker: pytest_mock.MockerFixture) -> None:
    lane_surveyor, _ = surveyor(mocker)
    lane = dataclasses.replace(SURVEY_LANE, faces=SURVEY_LANE.faces[1:], foot_radius=4.0, crest_radius=3.0)

    section = lane_surveyor.survey(lane).sections[0]

    assert (4.0, 3.0, lane.name) == (section.foot_radius, section.crest_radius, section.name)
    assert lane.run_out == pytest.approx(section.crest_start() - section.run_out_start)


def test_surveyor_refuses_arcs_that_run_into_each_other_on_the_shelf(mocker: pytest_mock.MockerFixture) -> None:
    lane_surveyor, parts = surveyor(mocker)
    parts["terrain"].evaluate.side_effect = lambda points: LANE_TERRAIN_TOP - LANE_GENTLE_HILL * points[..., 0]

    with pytest.raises(ValueError, match=f"^{SURVEY_LANE.name}: the upper slope ends"):
        lane_surveyor.survey(dataclasses.replace(SURVEY_LANE, foot_radius=40.0, crest_radius=8.5))


@pytest.mark.parametrize(("hill", "grade"), LANE_STEEP_HILL_CASES)
def test_surveyor_refuses_a_crest_that_never_meets_a_steeper_hillside(
    hill: float, grade: float, mocker: pytest_mock.MockerFixture
) -> None:
    lane_surveyor, parts = surveyor(mocker)
    parts["terrain"].evaluate.side_effect = lambda points: LANE_TERRAIN_TOP - hill * points[..., 0]
    lane = dataclasses.replace(SURVEY_LANE, faces=SURVEY_LANE.faces[:1], grade=grade, crest_radius=LANE_CREST_RADIUS)

    with pytest.raises(ValueError, match=f"^{SURVEY_LANE.name}: at grade {grade} the crest doesn't reach the ground"):
        lane_surveyor.survey(lane)


def test_surveyor_takes_the_crest_height_at_the_edge_when_the_lane_is_already_above_the_ground(
    mocker: pytest_mock.MockerFixture,
) -> None:
    lane_surveyor, parts = surveyor(mocker)
    parts["terrain"].evaluate.side_effect = lambda points: LANE_TERRAIN_TOP - LANE_GENTLE_HILL * points[..., 0]
    lane = dataclasses.replace(SURVEY_LANE, faces=(LaneFace(0, LANE_FAR_FOOT_OFFSET),), crest_radius=LANE_CREST_RADIUS)

    section = lane_surveyor.survey(lane).sections[0]

    assert section.crest_start() > 0.0
    assert LANE_TERRAIN_TOP == pytest.approx(section.top_height)


def banked(lane_geometry: ClimbLaneGeometry) -> ClimbLaneGeometry:
    return dataclasses.replace(lane_geometry, lane=dataclasses.replace(lane_geometry.lane, bank_slope=LANE_BANK_SLOPE))


def test_feature_apply_banks_the_ground_beside_the_lane_at_the_bank_slope() -> None:
    subject = banked(geometry())
    x, y = LANE_ORIGIN
    half_width = subject.lane.width / 2.0
    ground = np.zeros(LANE_GRID_SHAPE)

    result = ClimbLaneFeature(subject, far_from_roads(), GridWindows(LANE_GRID_SHAPE)).apply(ground)

    beside = [grid_value(result.heights, x + 30.0, y + half_width + run) for run in (4.0, 6.0)]
    assert [7.0 - LANE_BANK_SLOPE * run for run in (4.0, 6.0)] == pytest.approx(beside)
    assert bool(np.all(result.heights >= ground)) is True


@pytest.mark.parametrize("bank_slope", HIGH_SLOPE_BANKS)
@pytest.mark.parametrize("ground", HIGH_SLOPE_GROUNDS)
def test_feature_apply_banks_a_lane_the_same_as_over_the_whole_grid(ground: float, bank_slope: float) -> None:
    lane = dataclasses.replace(geometry().lane, bank_slope=bank_slope)
    subject = dataclasses.replace(geometry(), lane=lane, sections=(LaneSection(*LANE_HIGH_SECTION),))
    heights = np.full(LANE_GRID_SHAPE, ground)

    result, whole = (
        ClimbLaneFeature(subject, far_from_roads(), windows(LANE_GRID_SHAPE)).apply(heights)
        for windows in (GridWindows, WholeGridWindows)
    )

    np.testing.assert_allclose(whole.heights, result.heights, atol=FLOAT_TOLERANCE)
    for expected, area in zip(whole.areas, result.areas, strict=True):
        np.testing.assert_array_equal(expected.mask, area.mask)


def test_feature_apply_returns_the_bank_as_its_own_area_beside_the_lane() -> None:
    subject = banked(geometry())

    core, bank = (
        ClimbLaneFeature(subject, far_from_roads(), GridWindows(LANE_GRID_SHAPE)).apply(np.zeros(LANE_GRID_SHAPE)).areas
    )

    assert (LANE_TEST[0], f"{LANE_TEST[0]}_bank", LANE_TEST[-1]) == (core.name, bank.name, bank.surface)
    assert (True, False) == (bool(np.any(bank.mask)), bool(np.any(bank.mask & core.mask)))


def test_feature_apply_never_lowers_high_ground_beside_the_lane_with_a_bank() -> None:
    ground = np.full(LANE_GRID_SHAPE, 50.0)
    subject = banked(geometry())
    beside = subject.lateral_weights(GridWindows(LANE_GRID_SHAPE).around(np.zeros((1, 2)), 1000.0).points) == 0.0

    result = ClimbLaneFeature(subject, far_from_roads(), GridWindows(LANE_GRID_SHAPE)).apply(ground)

    np.testing.assert_array_equal(ground[beside], result.heights[beside])


def test_feature_apply_keeps_an_arc_across_a_road_and_the_road_on_the_straight() -> None:
    lane = dataclasses.replace(geometry().lane, foot_radius=8.0)
    section = dataclasses.replace(geometry().sections[1], foot_radius=8.0)
    subject = dataclasses.replace(geometry(), lane=lane, sections=(section,))
    x, y = LANE_ORIGIN
    stations = np.array([25.0, section.foot, section.foot + 1.0])

    heights = ClimbLaneFeature(subject, np.zeros(LANE_GRID_SHAPE), GridWindows(LANE_GRID_SHAPE)).apply(
        np.zeros(LANE_GRID_SHAPE)
    )

    assert [0.0, *section.heights(stations[1:])] == pytest.approx([
        grid_value(heights.heights, x + station, y) for station in stations
    ])


def test_feature_apply_blends_the_terrain_to_the_lane_profile() -> None:
    lane_geometry = geometry()
    heights = np.zeros(LANE_GRID_SHAPE)

    result = ClimbLaneFeature(lane_geometry, far_from_roads(), GridWindows(LANE_GRID_SHAPE)).apply(heights)

    x, y = LANE_ORIGIN
    assert [14.5, 7.0, 0.5 * 14.5, 0.0, 0.0] == pytest.approx([
        grid_value(result.heights, x + 5.0, y),
        grid_value(result.heights, x + 30.0, y),
        grid_value(result.heights, x + 5.0, y + 6.0),
        grid_value(result.heights, x + 5.0, y + 8.0),
        grid_value(result.heights, x + 50.0, y),
    ])


def test_feature_apply_mixes_toward_the_terrain_by_the_road_factor() -> None:
    heights = np.full(LANE_GRID_SHAPE, 4.0)
    road_distances = far_from_roads()
    x, y = LANE_ORIGIN
    road_distances[round(y), round(x + 5.0)] = 0.0
    road_distances[round(y), round(x - 2.0)] = 2.0
    road_distances[round(y), round(x + 6.0)] = 1.0

    result = ClimbLaneFeature(geometry(), road_distances, GridWindows(LANE_GRID_SHAPE)).apply(heights)

    assert [4.0, 4.0 + 0.5 * (17.0 - 4.0), 14.0] == pytest.approx([
        grid_value(result.heights, x + 5.0, y),
        grid_value(result.heights, x - 2.0, y),
        grid_value(result.heights, x + 6.0, y),
    ])


def test_feature_apply_keeps_the_grade_up_to_the_top_when_the_run_out_is_shorter_than_the_blend() -> None:
    x, y = LANE_ORIGIN
    stations = np.arange(LANE_GRID_SHAPE[1]) - x
    road_distances = np.tile(np.maximum(stations - LANE_ROAD_EDGE_STATION, 0.0), (LANE_GRID_SHAPE[0], 1))
    section = LaneSection(*LANE_SECTIONS[0])
    slope = np.arange(section.top, section.foot + 1.0)

    result = ClimbLaneFeature(geometry(), road_distances, GridWindows(LANE_GRID_SHAPE)).apply(np.zeros(LANE_GRID_SHAPE))

    np.testing.assert_allclose(
        section.heights(slope), [grid_value(result.heights, x + station, y) for station in slope]
    )
    assert 0.0 == grid_value(result.heights, x + LANE_ROAD_EDGE_STATION, y)


def test_feature_road_factors_are_zero_on_a_road() -> None:
    result = ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).road_factors(
        np.zeros(4), np.array([0.0, 1.0, 3.0, 10.0])
    )

    np.testing.assert_array_equal(np.zeros(4), result)


def test_feature_road_factors_are_one_on_the_slope_off_a_road() -> None:
    result = ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).road_factors(
        np.array([0.01, 0.5, 1.0, 4.0, 9.0, np.inf]), np.zeros(6)
    )

    np.testing.assert_allclose(np.ones(6), result)


@pytest.mark.parametrize(
    ("road_distance", "slope_distance", "expected"),
    [
        (1.0, 6.0, 0.5 * (1.0 - math.cos(math.pi / 4.0))),
        (2.0, 6.0, 0.5),
        (3.0, 6.0, 0.5 * (1.0 - math.cos(math.pi * 3.0 / 4.0))),
        (4.0, 6.0, 1.0),
        (5.0, 1.0, 1.0),
        (2.0, 2.0, 0.5),
        (np.inf, 2.0, 1.0),
    ],
)
def test_feature_road_factors_rise_over_the_full_blend_with_room_to_spare(
    road_distance: float, slope_distance: float, expected: float
) -> None:
    result = ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).road_factors(
        np.array([road_distance]), np.array([slope_distance])
    )

    np.testing.assert_allclose([expected], result, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize(
    ("road_distance", "slope_distance", "expected"),
    [
        (1.0, 1.0, 0.5),
        (1.0, 2.0, 0.25),
        (0.5, 0.5, 0.5),
        (2.0, 1.0, 0.75),
        (1.0, 0.0, 1.0),
    ],
)
def test_feature_road_factors_rise_over_the_room_left_when_it_is_shorter_than_the_blend(
    road_distance: float, slope_distance: float, expected: float
) -> None:
    result = ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).road_factors(
        np.array([road_distance]), np.array([slope_distance])
    )

    np.testing.assert_allclose([expected], result, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("room", LANE_RUN_OUT_ROOMS)
def test_feature_road_factors_rise_smoothly_from_the_road_edge_to_the_slope(room: float) -> None:
    road_distances = np.linspace(0.0, room, LANE_ROAD_FACTOR_SAMPLES)
    taper = min(room, LANE_TEST[4])

    result = ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).road_factors(
        road_distances, room - road_distances
    )

    steps = np.diff(result)
    assert (0.0, 1.0) == pytest.approx((result[0], result[-1]))
    assert bool(np.all(steps >= 0.0)) is True
    assert float(np.max(steps)) <= math.pi / 2.0 * (road_distances[1] / taper) + FLOAT_TOLERANCE


@pytest.mark.parametrize("room", LANE_RUN_OUT_ROOMS)
def test_feature_road_factors_have_no_step_at_the_road_edge(room: float) -> None:
    result = ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).road_factors(
        np.array([LANE_ROAD_EDGE_OFFSET]), np.array([room - LANE_ROAD_EDGE_OFFSET])
    )

    assert float(result[0]) < LANE_ROAD_EDGE_FACTOR_LIMIT


def test_feature_apply_leaves_the_given_heights_unchanged() -> None:
    heights = np.zeros(LANE_GRID_SHAPE)

    ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).apply(heights)

    np.testing.assert_array_equal(np.zeros(LANE_GRID_SHAPE), heights)


def test_feature_apply_returns_the_lane_area_named_after_the_lane() -> None:
    lane_geometry = geometry()
    points = GridWindows(LANE_GRID_SHAPE).around(np.zeros((1, 2)), 1000.0).points

    result = ClimbLaneFeature(lane_geometry, far_from_roads(), GridWindows(LANE_GRID_SHAPE)).apply(
        np.zeros(LANE_GRID_SHAPE)
    )

    assert [(LANE_TEST[0], LANE_TEST[-1])] == [(area.name, area.surface) for area in result.areas]
    np.testing.assert_array_equal(lane_geometry.footprint(points, 0.0), result.areas[0].mask)


def test_feature_gap_mask_is_the_footprint_widened_by_the_blend() -> None:
    lane_geometry = geometry()
    points = GridWindows(LANE_GRID_SHAPE).around(np.zeros((1, 2)), 1000.0).points

    result = ClimbLaneFeature(lane_geometry, far_from_roads(), GridWindows(LANE_GRID_SHAPE)).gap_mask(LANE_GRID_SHAPE)

    np.testing.assert_array_equal(lane_geometry.footprint(points, lane_geometry.lane.blend), result)


def test_feature_gap_mask_takes_the_shape_asked_for() -> None:
    shape = (LANE_GRID_SHAPE[0] + 5, LANE_GRID_SHAPE[1] + 3)

    result = ClimbLaneFeature(geometry(), far_from_roads(), GridWindows(LANE_GRID_SHAPE)).gap_mask(shape)

    assert (shape, False) == (result.shape, bool(np.any(result[LANE_GRID_SHAPE[0] :, :])))


def test_climb_lanes_surveys_every_lane_on_the_pit_terrain(
    quarry_layout: QuarryLayout, climbs: Climbs, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{CLIMB_LANES}.{name}")
        for name in ("pit_height_field", "sample_outline", "NormalLines", "ClimbLaneSurveyor")
    }
    layout = dataclasses.replace(quarry_layout, climbs=climbs)
    survey = patched["ClimbLaneSurveyor"].return_value.survey
    survey.side_effect = lambda lane: ("surveyed", lane.name)

    result = climb_lanes(layout)

    patched["pit_height_field"].assert_called_once_with(layout)
    patched["sample_outline"].assert_called_once_with(layout.outline)
    patched["NormalLines"].assert_called_once_with(patched["sample_outline"].return_value)
    patched["ClimbLaneSurveyor"].assert_called_once_with(
        patched["pit_height_field"].return_value, patched["NormalLines"].return_value
    )
    assert (("surveyed", "main_climb"), ("surveyed", "short_climb")) == result


def test_climb_lanes_needs_a_climbs_section(quarry_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    patched = mocker.patch(f"{CLIMB_LANES}.pit_height_field")

    with pytest.raises(LayoutFormatError) as error_info:
        climb_lanes(quarry_layout)

    assert "layout.climbs: missing" == str(error_info.value)
    patched.assert_called_once_with(quarry_layout)
