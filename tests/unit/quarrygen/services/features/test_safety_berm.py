import math
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.features.safety_berm import BermGaps, RampGaps, SafetyBermFeature
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.mask_distance import SmoothMaskDistance
from quarrygen.services.layout.quarry_layout import SafetyBerm
from quarrygen.services.profile.terrace_profile import EdgeDepths
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.features import (
    BERM_GAP_ROWS,
    BERM_LIP_EDGE_X,
    BERM_PEAK_TOLERANCE,
    BERM_RIM_EDGE_X,
    BERM_SLOPE_STEP,
    BERM_TEST,
    FEATURE_GRID_SHAPE,
    FEATURE_SHELF_HEIGHT,
    GAP_DISTANCES,
    GAP_FACTORS,
    GAP_TAPER,
)
from tests.constants.layout import FLOAT_TOLERANCE

BERM = SafetyBerm(*BERM_TEST)
HALF_WIDTH = BERM.width / 2.0
RIM_PEAK_COLUMN = int(BERM_RIM_EDGE_X + BERM.rim_offset)
LIP_PEAK_COLUMN = int(BERM_LIP_EDGE_X + BERM.lip_offset)
MIDDLE_ROW = FEATURE_GRID_SHAPE[0] // 2


def straight_edges(points: FloatArray) -> EdgeDepths:
    return EdgeDepths(points[..., 0] - BERM_RIM_EDGE_X, points[..., 0] - BERM_LIP_EDGE_X)


def outline() -> FloatArray:
    rows, columns = FEATURE_GRID_SHAPE
    return np.array([[0.0, 0.0], [columns - 1.0, rows - 1.0]])


def ramp_gaps(ramps: BoolArray) -> RampGaps:
    return RampGaps(ramps, BERM.ramp_taper, BERM.height, SmoothMaskDistance())


def no_ramps() -> BoolArray:
    return np.zeros(FEATURE_GRID_SHAPE, dtype=np.bool_)


def ramp_on_the_first_rows() -> BoolArray:
    ramps = no_ramps()
    ramps[:BERM_GAP_ROWS] = True
    return ramps


def feature(
    mocker: pytest_mock.MockerFixture, gaps: FloatArray | None = None, ramps: BoolArray | None = None
) -> tuple[SafetyBermFeature, Any]:
    edges = mocker.MagicMock()
    edges.outline_distances.side_effect = lambda points: np.zeros(points.shape[:-1])
    edges.edge_depths.side_effect = lambda points, distances: straight_edges(points)
    edges.evaluate.side_effect = lambda points, distances: np.full(points.shape[:-1], FEATURE_SHELF_HEIGHT)
    return (
        SafetyBermFeature(
            BERM,
            edges,
            outline(),
            1.0,
            np.ones(FEATURE_GRID_SHAPE) if gaps is None else gaps,
            ramp_gaps(no_ramps() if ramps is None else ramps),
            GridWindows(FEATURE_GRID_SHAPE),
        ),
        edges,
    )


def gaps_on_the_first_rows() -> FloatArray:
    gaps = np.ones(FEATURE_GRID_SHAPE)
    gaps[:BERM_GAP_ROWS] = 0.0
    return gaps


def shelf() -> FloatArray:
    return np.full(FEATURE_GRID_SHAPE, FEATURE_SHELF_HEIGHT)


def test_berm_gaps_factor_is_zero_on_the_road_and_rises_to_one_over_the_taper(
    mocker: pytest_mock.MockerFixture,
) -> None:
    distance = mocker.MagicMock()
    distance.evaluate.return_value = np.asarray(GAP_DISTANCES)
    road_mask = np.zeros(len(GAP_DISTANCES), dtype=np.bool_)

    result = BermGaps(GAP_TAPER, distance).factor(road_mask)

    distance.evaluate.assert_called_once_with(road_mask, GAP_TAPER)
    np.testing.assert_allclose(GAP_FACTORS, result, atol=FLOAT_TOLERANCE)


def test_berm_gaps_factor_is_one_out_of_reach(mocker: pytest_mock.MockerFixture) -> None:
    distance = mocker.MagicMock()
    distance.evaluate.return_value = np.array([np.inf])

    result = BermGaps(GAP_TAPER, distance).factor(np.zeros(1, dtype=np.bool_))

    np.testing.assert_allclose([1.0], result)


def test_bump_peaks_at_the_berm_height_within_tolerance(mocker: pytest_mock.MockerFixture) -> None:
    result = feature(mocker)[0].bump(np.linspace(-HALF_WIDTH, HALF_WIDTH, 101))

    assert abs(float(np.max(result)) - BERM.height) <= BERM_PEAK_TOLERANCE


def test_bump_is_the_full_height_on_its_centre_line_and_zero_from_half_its_width(
    mocker: pytest_mock.MockerFixture,
) -> None:
    offsets = np.array([0.0, -HALF_WIDTH, HALF_WIDTH, 2.0 * BERM.width, -2.0 * BERM.width])

    np.testing.assert_allclose(
        [BERM.height, 0.0, 0.0, 0.0, 0.0], feature(mocker)[0].bump(offsets), atol=FLOAT_TOLERANCE
    )


def test_bump_is_symmetric(mocker: pytest_mock.MockerFixture) -> None:
    offsets = np.linspace(0.0, BERM.width, 41)
    berm = feature(mocker)[0]

    np.testing.assert_allclose(berm.bump(offsets), berm.bump(-offsets))


def test_bump_cross_section_slope_is_at_most_the_rideable_slope(mocker: pytest_mock.MockerFixture) -> None:
    offsets = np.arange(-BERM.width, BERM.width, BERM_SLOPE_STEP)

    slopes = np.abs(np.diff(feature(mocker)[0].bump(offsets))) / BERM_SLOPE_STEP

    assert bool(np.max(slopes) <= BERM.max_slope) is True


def test_cross_section_is_the_larger_of_the_rim_bump_and_the_lip_bump(mocker: pytest_mock.MockerFixture) -> None:
    depths = EdgeDepths(
        np.array([BERM.rim_offset, BERM.rim_offset + 2.0, -50.0]),
        np.array([-50.0, BERM.lip_offset + 1.0, BERM.lip_offset]),
    )
    lip_side = BERM.height * 0.5 * (1.0 + math.cos(math.pi * 1.0 / HALF_WIDTH))

    result = feature(mocker)[0].cross_section(depths)

    np.testing.assert_allclose([BERM.height, lip_side, BERM.height], result, atol=FLOAT_TOLERANCE)


def test_apply_raises_a_berm_on_the_rim_and_on_the_lip(mocker: pytest_mock.MockerFixture) -> None:
    result = feature(mocker)[0].apply(shelf())

    np.testing.assert_allclose(
        [FEATURE_SHELF_HEIGHT + BERM.height] * 2,
        result.heights[MIDDLE_ROW, [RIM_PEAK_COLUMN, LIP_PEAK_COLUMN]],
        atol=FLOAT_TOLERANCE,
    )


def test_apply_leaves_the_ground_between_and_beyond_the_berms_unchanged(mocker: pytest_mock.MockerFixture) -> None:
    result = feature(mocker)[0].apply(shelf())
    columns = np.arange(FEATURE_GRID_SHAPE[1])
    away = (np.abs(columns - RIM_PEAK_COLUMN) >= HALF_WIDTH) & (np.abs(columns - LIP_PEAK_COLUMN) >= HALF_WIDTH)

    np.testing.assert_allclose(FEATURE_SHELF_HEIGHT, result.heights[:, away], atol=FLOAT_TOLERANCE)


def test_apply_leaves_no_berm_where_the_gap_factor_is_zero(mocker: pytest_mock.MockerFixture) -> None:
    result = feature(mocker, gaps_on_the_first_rows())[0].apply(shelf())

    np.testing.assert_allclose(FEATURE_SHELF_HEIGHT, result.heights[:BERM_GAP_ROWS], atol=FLOAT_TOLERANCE)
    assert bool(np.any(result.areas[0].mask[:BERM_GAP_ROWS])) is False


def test_apply_fades_the_berm_out_beside_a_ramp_at_ground_level_over_the_ramp_taper(
    mocker: pytest_mock.MockerFixture,
) -> None:
    result = feature(mocker, None, ramp_on_the_first_rows())[0].apply(shelf())

    rises = result.heights[:, RIM_PEAK_COLUMN] - FEATURE_SHELF_HEIGHT
    steps = np.maximum(np.arange(FEATURE_GRID_SHAPE[0]) - (BERM_GAP_ROWS - 1), 0) / BERM.ramp_taper
    expected = BERM.height * 0.5 * (1.0 - np.cos(np.pi * np.minimum(steps, 1.0)))
    np.testing.assert_allclose(expected, rises, atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("cut", [-1.01 * BERM.height, 1.01 * BERM.height])
def test_apply_keeps_the_berm_where_the_ramp_runs_below_or_above_the_ground(
    cut: float, mocker: pytest_mock.MockerFixture
) -> None:
    ground = shelf() + cut

    result = feature(mocker, None, ramp_on_the_first_rows())[0].apply(ground)

    np.testing.assert_allclose(BERM.height, (result.heights - ground)[:, RIM_PEAK_COLUMN], atol=FLOAT_TOLERANCE)


def test_apply_scales_the_berm_by_the_gap_factor(mocker: pytest_mock.MockerFixture) -> None:
    gaps = np.full(FEATURE_GRID_SHAPE, 0.25)

    result = feature(mocker, gaps)[0].apply(shelf())

    np.testing.assert_allclose(
        FEATURE_SHELF_HEIGHT + 0.25 * BERM.height, result.heights[MIDDLE_ROW, RIM_PEAK_COLUMN], atol=FLOAT_TOLERANCE
    )


def test_apply_returns_the_berm_area_on_the_flat_side_of_each_edge(mocker: pytest_mock.MockerFixture) -> None:
    columns = np.arange(FEATURE_GRID_SHAPE[1])
    on_rim = (np.abs(columns - RIM_PEAK_COLUMN) < HALF_WIDTH) & (columns <= BERM_RIM_EDGE_X)
    on_lip = (np.abs(columns - LIP_PEAK_COLUMN) < HALF_WIDTH) & (columns <= BERM_LIP_EDGE_X)
    on_berm = on_rim | on_lip
    expected = np.repeat(on_berm[np.newaxis, :], FEATURE_GRID_SHAPE[0], axis=0)
    expected[:BERM_GAP_ROWS] = False

    result = feature(mocker, gaps_on_the_first_rows())[0].apply(shelf())

    assert 1 == len(result.areas)
    assert ("safety_berm", BERM.surface) == (result.areas[0].name, result.areas[0].surface)
    np.testing.assert_array_equal(expected, result.areas[0].mask)


def test_apply_measures_the_edge_depths_of_every_window_point(mocker: pytest_mock.MockerFixture) -> None:
    berm, edges = feature(mocker)

    berm.apply(shelf())

    assert (*FEATURE_GRID_SHAPE, 2) == edges.edge_depths.call_args.args[0].shape


def test_apply_measures_the_outline_distance_of_its_points_once_for_both_results(
    mocker: pytest_mock.MockerFixture,
) -> None:
    berm, edges = feature(mocker)
    measured = np.zeros(FEATURE_GRID_SHAPE)
    edges.outline_distances.side_effect = None
    edges.outline_distances.return_value = measured

    berm.apply(shelf())

    edges.outline_distances.assert_called_once()
    points = edges.outline_distances.call_args.args[0]
    edges.edge_depths.assert_called_once_with(points, measured)
    edges.evaluate.assert_called_once_with(points, measured)


def test_apply_leaves_the_given_heights_unchanged(mocker: pytest_mock.MockerFixture) -> None:
    heights = shelf()

    feature(mocker)[0].apply(heights)

    np.testing.assert_allclose(shelf(), heights)
