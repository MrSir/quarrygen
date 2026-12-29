import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import BANK_AREA_MIN_RISE, LANDSCAPE_MAX_FACE_SLOPE, LOWER_FACE_INDEX
from quarrygen.services.climbs.climb_lane import LaneLine
from quarrygen.services.climbs.lane_section import LaneSection
from quarrygen.services.features.rubble_slope import (
    RubbleSlopeFeature,
    RubbleSlopeGeometry,
    RubbleSlopeSurveyor,
)
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import RubbleSlope
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.climbs import HIGH_SLOPE_BANKS, HIGH_SLOPE_GROUNDS
from tests.constants.features import (
    RUBBLE_BOTTOM_HEIGHT,
    RUBBLE_FACE_WIDTH,
    RUBBLE_GRID_SHAPE,
    RUBBLE_HIGH_SECTION,
    RUBBLE_ORIGIN,
    RUBBLE_TEST,
    RUBBLE_TOP_HEIGHT,
)
from tests.constants.layout import FLOAT_TOLERANCE
from tests.whole_grid import WholeGridWindows

SLOPE = RubbleSlope(*RUBBLE_TEST)
ROW = int(RUBBLE_ORIGIN[1])


def geometry(slope: RubbleSlope = SLOPE) -> RubbleSlopeGeometry:
    rise = RUBBLE_TOP_HEIGHT - RUBBLE_BOTTOM_HEIGHT
    section = LaneSection(
        0.0,
        0.0,
        rise / slope.slope,
        RUBBLE_TOP_HEIGHT,
        RUBBLE_BOTTOM_HEIGHT,
        slope.slope,
        slope.foot_radius,
        slope.crest_radius,
        slope.name,
    )
    return RubbleSlopeGeometry(slope, LaneLine(np.asarray(RUBBLE_ORIGIN), np.array([1.0, 0.0])), section)


def points() -> FloatArray:
    rows, columns = RUBBLE_GRID_SHAPE
    return vertex_grid(columns - 1.0, rows - 1.0, 1.0)


def face() -> FloatArray:
    depths = points()[..., 0] - RUBBLE_ORIGIN[0]
    heights = np.interp(depths, [0.0, RUBBLE_FACE_WIDTH], [RUBBLE_TOP_HEIGHT, RUBBLE_BOTTOM_HEIGHT])
    return np.asarray(heights, dtype=np.float64)


def applied(slope: RubbleSlope = SLOPE) -> Any:
    return RubbleSlopeFeature(geometry(slope), GridWindows(RUBBLE_GRID_SHAPE)).apply(face())


def test_the_core_follows_the_slope_from_the_crest_to_the_foot() -> None:
    subject = geometry()
    grid = points()
    stations = subject.line.stations(grid)
    core = (stations >= subject.section.crest_start()) & subject.footprint(grid)

    np.testing.assert_allclose(subject.section.heights(stations[core]), applied().heights[core])


def test_the_banks_never_leave_the_ground_steeper_than_the_bank_slope_from_the_plane() -> None:
    subject = geometry()
    grid = points()
    plane = subject.section.heights(subject.line.stations(grid))
    distance = np.hypot(subject.lateral_excess(grid), subject.section.slope_distances(subject.line.stations(grid)))

    surface = subject.surface(grid, face())

    assert float(np.max(np.abs(surface - plane) - SLOPE.bank_slope * distance)) <= FLOAT_TOLERANCE


def test_the_surface_lies_between_the_ground_and_the_plane() -> None:
    subject = geometry()
    grid = points()
    ground = np.random.default_rng(3).uniform(0.0, 40.0, RUBBLE_GRID_SHAPE)
    plane = subject.section.heights(subject.line.stations(grid))

    surface = subject.surface(grid, ground)

    assert bool(np.all(surface >= np.minimum(ground, plane) - FLOAT_TOLERANCE)) is True
    assert bool(np.all(surface <= np.maximum(ground, plane) + FLOAT_TOLERANCE)) is True


def test_apply_changes_the_ground_the_same_as_over_the_whole_grid() -> None:
    subject = geometry()
    whole = subject.surface(points(), face()) + subject.berm(points())

    np.testing.assert_allclose(whole, applied().heights, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("bank_slope", HIGH_SLOPE_BANKS)
@pytest.mark.parametrize("ground", HIGH_SLOPE_GROUNDS)
def test_apply_banks_a_slope_far_from_the_ground_the_same_as_over_the_whole_grid(
    ground: float, bank_slope: float
) -> None:
    slope = dataclasses.replace(SLOPE, bank_slope=bank_slope, foot_radius=0.0, crest_radius=0.0)
    section = LaneSection(*RUBBLE_HIGH_SECTION, slope.slope)
    subject = dataclasses.replace(geometry(slope), section=section)
    heights = np.full(RUBBLE_GRID_SHAPE, ground)

    result, whole = (
        RubbleSlopeFeature(subject, windows(RUBBLE_GRID_SHAPE)).apply(heights)
        for windows in (GridWindows, WholeGridWindows)
    )

    np.testing.assert_allclose(whole.heights, result.heights, atol=FLOAT_TOLERANCE)
    for expected, area in zip(whole.areas, result.areas, strict=True):
        np.testing.assert_array_equal(expected.mask, area.mask)


@pytest.mark.parametrize("berm_width", [0.5, 4.0, 30.0])
def test_apply_on_ground_level_with_the_slope_keeps_the_whole_berm(berm_width: float) -> None:
    slope = dataclasses.replace(SLOPE, berm_width=berm_width, bank_slope=5.7)
    subject = geometry(slope)
    ground = subject.section.heights(subject.line.stations(points()))

    result = RubbleSlopeFeature(subject, GridWindows(RUBBLE_GRID_SHAPE)).apply(ground)

    np.testing.assert_allclose(ground + subject.berm(points()), result.heights, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize(
    ("ground", "rise"), [((15.0, 27.0), 12.0), ((20.0, 20.0), 12.0), ((0.0, 0.0), 27.0), ((60.0, 60.0), 45.0)]
)
def test_bank_reach_is_the_run_down_the_whole_relief_of_the_ground_and_the_slope(
    ground: tuple[float, float], rise: float
) -> None:
    assert rise / SLOPE.bank_slope == pytest.approx(geometry().bank_reach(np.array(ground)))


@pytest.mark.parametrize("bank_slope", [0.9, 5.7, 8.0])
def test_the_cut_behind_the_crest_and_the_fill_past_the_foot_stand_at_the_landscape_limit(bank_slope: float) -> None:
    subject = geometry(dataclasses.replace(SLOPE, bank_slope=bank_slope))
    section = subject.section
    behind, past = subject.line.points(np.array([section.crest_start() - 2.0, section.foot_end() + 2.0]))
    steepest = max(bank_slope, LANDSCAPE_MAX_FACE_SLOPE)

    cut = subject.surface(np.array([behind, past]), np.full(2, 1000.0))
    fill = subject.surface(np.array([behind, past]), np.full(2, -1000.0))

    assert [RUBBLE_TOP_HEIGHT + 2.0 * steepest, RUBBLE_BOTTOM_HEIGHT + 2.0 * bank_slope] == pytest.approx(cut.tolist())
    assert [RUBBLE_TOP_HEIGHT - 2.0 * bank_slope, RUBBLE_BOTTOM_HEIGHT - 2.0 * steepest] == pytest.approx(fill.tolist())


def test_apply_leaves_the_given_heights_unchanged() -> None:
    ground = face()

    RubbleSlopeFeature(geometry(), GridWindows(RUBBLE_GRID_SHAPE)).apply(ground)

    np.testing.assert_array_equal(face(), ground)


def test_the_berm_peaks_at_its_height_half_its_width_above_the_crest() -> None:
    subject = geometry()
    stations = np.linspace(subject.berm_start(), subject.section.crest_start(), 5)

    berm = subject.berm(subject.line.points(stations))

    np.testing.assert_allclose(np.array([0.0, 0.5, 1.0, 0.5, 0.0]) * SLOPE.berm_height, berm, atol=FLOAT_TOLERANCE)


def test_the_berm_stays_off_the_slope_and_tapers_beside_it() -> None:
    subject = geometry()
    middle = subject.berm_start() + SLOPE.berm_width / 2.0
    edge = SLOPE.width / 2.0
    places = [
        (middle, edge),
        (middle, edge + SLOPE.berm_width / 4.0),
        (middle, edge + SLOPE.berm_width / 2.0),
        (10.0, 0.0),
    ]
    grid = np.array([[RUBBLE_ORIGIN[0] + station, RUBBLE_ORIGIN[1] + lateral] for station, lateral in places])

    np.testing.assert_allclose(
        np.array([1.0, 0.5, 0.0, 0.0]) * SLOPE.berm_height, subject.berm(grid), atol=FLOAT_TOLERANCE
    )


def test_a_slope_without_a_berm_height_has_no_berm() -> None:
    assert 0.0 == float(np.max(geometry(dataclasses.replace(SLOPE, berm_height=0.0)).berm(points())))


def test_apply_returns_the_slope_and_its_banks_as_separate_areas() -> None:
    result = applied()
    core, banks = result.areas
    raised = np.abs(geometry().surface(points(), face()) - face()) > BANK_AREA_MIN_RISE

    assert [("test_rubble", "Gravel"), ("test_rubble_bank", "Gravel")] == [
        (area.name, area.surface) for area in result.areas
    ]
    np.testing.assert_array_equal(geometry().footprint(points()), core.mask)
    np.testing.assert_array_equal(raised & ~core.mask, banks.mask)
    assert bool(np.any(banks.mask)) is True


def test_gap_mask_is_the_footprint_from_the_berm_to_the_foot() -> None:
    mask = RubbleSlopeFeature(geometry(), GridWindows(RUBBLE_GRID_SHAPE)).gap_mask(RUBBLE_GRID_SHAPE)
    stations = points()[ROW, mask[ROW], 0] - RUBBLE_ORIGIN[0]

    np.testing.assert_array_equal(geometry().footprint(points()), mask)
    assert float(np.min(stations)) == pytest.approx(geometry().berm_start(), abs=1.0)
    assert float(np.max(stations)) == pytest.approx(geometry().section.foot_end(), abs=1.0)


def surveyor(mocker: pytest_mock.MockerFixture, hill: float = 0.0) -> tuple[RubbleSlopeSurveyor, Any, Any]:
    terrain, fall_lines = mocker.MagicMock(), mocker.MagicMock()
    fall_lines.line.return_value = LaneLine(np.zeros(2), np.array([1.0, 0.0]))
    fall_lines.stations.return_value = np.arange(-60.0, 61.0)
    fall_lines.coordinates.return_value = np.arange(-60.0, 61.0) / 10.0
    terrain.evaluate.side_effect = lambda places: RUBBLE_TOP_HEIGHT - hill * places[..., 0]
    terrain.face_bottom.return_value = RUBBLE_BOTTOM_HEIGHT
    return RubbleSlopeSurveyor(terrain, fall_lines), terrain, fall_lines


@pytest.mark.parametrize(("face_index", "edge"), [(0, 0.0), (1, 20.0)])
def test_survey_starts_the_slope_its_edge_offset_past_the_top_of_its_face(
    face_index: int, edge: float, mocker: pytest_mock.MockerFixture
) -> None:
    subject, terrain, fall_lines = surveyor(mocker)

    result = subject.survey(dataclasses.replace(SLOPE, face=face_index))

    fall_lines.line.assert_called_once_with(SLOPE.angle_degrees)
    terrain.face_bottom.assert_called_once_with(face_index)
    assert edge + SLOPE.edge_offset == pytest.approx(result.section.top)
    assert (RUBBLE_TOP_HEIGHT - RUBBLE_BOTTOM_HEIGHT) / SLOPE.slope == pytest.approx(
        result.section.foot - result.section.top
    )
    assert (SLOPE.foot_radius, SLOPE.crest_radius) == (result.section.foot_radius, result.section.crest_radius)


@pytest.mark.parametrize("hill", [0.0, 0.04, 0.2, -0.1])
def test_survey_starts_the_crest_on_the_ground(hill: float, mocker: pytest_mock.MockerFixture) -> None:
    subject, _, _ = surveyor(mocker, hill)

    section = subject.survey(SLOPE).section

    assert RUBBLE_TOP_HEIGHT - hill * section.crest_start() == pytest.approx(section.top_height)


def test_survey_refuses_a_slope_that_starts_below_its_foot(mocker: pytest_mock.MockerFixture) -> None:
    subject, terrain, _ = surveyor(mocker)
    terrain.face_bottom.return_value = RUBBLE_TOP_HEIGHT + 1.0

    with pytest.raises(ValueError, match="^test_rubble: a slope of"):
        subject.survey(dataclasses.replace(SLOPE, face=LOWER_FACE_INDEX))
