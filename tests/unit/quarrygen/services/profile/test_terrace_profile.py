import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.profile.rounded_ramp import RoundedRamp
from quarrygen.services.profile.terrace_profile import EdgeDepths, TerraceProfile, terrace_height
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.terrain import (
    FAR_OUTSIDE_DISTANCE,
    LOWER_FACE_END,
    LOWER_FACE_MIDDLE_DEPTH,
    LOWER_FACE_START,
    PROFILE_SAMPLE_PHASES,
    PROFILE_SAMPLE_STEP,
    SHELF_MAX_WIDTH,
    SHELF_MIDDLE_DEPTH,
    SHELF_MIN_WIDTH,
    TERRACE_BENCH_HEIGHTS,
    TERRACE_FACE_ROUNDING,
    TERRACE_FACE_SLOPE,
    UPPER_FACE_END,
    UPPER_FACE_MIDDLE_DEPTH,
    UPPER_FACE_START,
)

UPPER_BENCH, LOWER_BENCH = TERRACE_BENCH_HEIGHTS


def full(distances: FloatArray, value: float) -> FloatArray:
    return np.full_like(distances, value)


def profile_height(distances: FloatArray) -> FloatArray:
    return terrace_height(
        distances,
        full(distances, SHELF_MIN_WIDTH),
        (full(distances, UPPER_BENCH), full(distances, LOWER_BENCH)),
        TERRACE_FACE_SLOPE,
        TERRACE_FACE_ROUNDING,
    )


def face_weight(depths: FloatArray) -> FloatArray:
    distances = -np.asarray(depths, dtype=np.float64)
    return TerraceProfile(TERRACE_FACE_SLOPE, RoundedRamp(TERRACE_FACE_ROUNDING)).face_weight(
        distances,
        full(distances, SHELF_MIN_WIDTH),
        full(distances, UPPER_BENCH),
        full(distances, LOWER_BENCH),
    )


def face_steps(phase: float) -> tuple[FloatArray, FloatArray]:
    distances = np.arange(FAR_OUTSIDE_DISTANCE, -2.0 * LOWER_FACE_END, -PROFILE_SAMPLE_STEP) - phase
    heights = profile_height(distances)
    steps = np.abs(np.diff(heights)) / PROFILE_SAMPLE_STEP
    pair_low = np.minimum(heights[:-1], heights[1:])
    pair_high = np.maximum(heights[:-1], heights[1:])
    return steps[pair_low >= LOWER_BENCH - FLOAT_TOLERANCE], steps[pair_high <= LOWER_BENCH + FLOAT_TOLERANCE]


def test_face_spans() -> None:
    shelf_widths = np.array([SHELF_MIN_WIDTH])
    spans = TerraceProfile(TERRACE_FACE_SLOPE, RoundedRamp(TERRACE_FACE_ROUNDING)).face_spans(
        shelf_widths,
        full(shelf_widths, UPPER_BENCH),
        full(shelf_widths, LOWER_BENCH),
    )

    np.testing.assert_allclose(
        [[UPPER_FACE_START], [UPPER_FACE_END], [LOWER_FACE_START], [LOWER_FACE_END]],
        [spans.upper_start, spans.upper_end, spans.lower_start, spans.lower_end],
    )


def test_face_spans_keep_a_zero_bench_wider_than_nothing() -> None:
    shelf_widths = np.array([SHELF_MIN_WIDTH])
    spans = TerraceProfile(TERRACE_FACE_SLOPE, RoundedRamp(TERRACE_FACE_ROUNDING)).face_spans(
        shelf_widths,
        np.zeros(1),
        np.zeros(1),
    )

    assert [True, True] == [
        bool(spans.upper_end[0] > spans.upper_start[0]),
        bool(spans.lower_end[0] > spans.lower_start[0]),
    ]


def test_height_subtracts_each_bench_times_its_ramp(mocker: pytest_mock.MockerFixture) -> None:
    ramp = mocker.MagicMock()
    ramp.rounding = TERRACE_FACE_ROUNDING
    ramp.evaluate.side_effect = [np.array([0.25]), np.array([0.5])]
    distances = np.array([-SHELF_MIDDLE_DEPTH])

    result = TerraceProfile(TERRACE_FACE_SLOPE, ramp).height(
        distances,
        full(distances, SHELF_MIN_WIDTH),
        full(distances, UPPER_BENCH),
        full(distances, LOWER_BENCH),
    )

    np.testing.assert_allclose([UPPER_BENCH * 0.75 + LOWER_BENCH * 0.5], result)


def test_height_passes_the_depth_and_each_face_span_to_the_ramp(mocker: pytest_mock.MockerFixture) -> None:
    ramp = mocker.MagicMock()
    ramp.rounding = TERRACE_FACE_ROUNDING
    ramp.evaluate.return_value = np.zeros(1)
    distances = np.array([-SHELF_MIDDLE_DEPTH])

    TerraceProfile(TERRACE_FACE_SLOPE, ramp).height(
        distances,
        full(distances, SHELF_MIN_WIDTH),
        full(distances, UPPER_BENCH),
        full(distances, LOWER_BENCH),
    )

    np.testing.assert_allclose(
        [
            [[SHELF_MIDDLE_DEPTH], [UPPER_FACE_START], [UPPER_FACE_END]],
            [[SHELF_MIDDLE_DEPTH], [LOWER_FACE_START], [LOWER_FACE_END]],
        ],
        [list(call.args) for call in ramp.evaluate.call_args_list],
    )


@pytest.mark.parametrize(
    ("distance", "expected"),
    [
        (FAR_OUTSIDE_DISTANCE, UPPER_BENCH + LOWER_BENCH),
        (0.0, UPPER_BENCH + LOWER_BENCH),
        (-SHELF_MIDDLE_DEPTH, LOWER_BENCH),
        (-2.0 * LOWER_FACE_END, 0.0),
    ],
)
def test_terrace_height_ground_rim_shelf_and_floor(distance: float, expected: float) -> None:
    assert expected == pytest.approx(float(profile_height(np.array([distance]))[0]))


def test_terrace_height_shelf_is_level_between_the_rounded_face_ends() -> None:
    distances = -np.linspace(UPPER_FACE_END + TERRACE_FACE_ROUNDING, LOWER_FACE_START - TERRACE_FACE_ROUNDING, 25)

    np.testing.assert_allclose(full(distances, LOWER_BENCH), profile_height(distances), atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("phase", PROFILE_SAMPLE_PHASES)
def test_terrace_height_steepest_one_metre_step_on_the_upper_face_is_the_face_slope(phase: float) -> None:
    assert TERRACE_FACE_SLOPE == pytest.approx(float(np.max(face_steps(phase)[0])))


@pytest.mark.parametrize("phase", PROFILE_SAMPLE_PHASES)
def test_terrace_height_steepest_one_metre_step_on_the_lower_face_is_the_face_slope(phase: float) -> None:
    assert TERRACE_FACE_SLOPE == pytest.approx(float(np.max(face_steps(phase)[1])))


@pytest.mark.parametrize(
    ("depth", "expected"),
    [
        (UPPER_FACE_START, 0.0),
        (UPPER_FACE_MIDDLE_DEPTH, 1.0),
        (UPPER_FACE_END, 0.0),
        (SHELF_MIDDLE_DEPTH, 0.0),
        (LOWER_FACE_START, 0.0),
        (LOWER_FACE_MIDDLE_DEPTH, 1.0),
        (LOWER_FACE_END, 0.0),
        (-FAR_OUTSIDE_DISTANCE, 0.0),
        (2.0 * LOWER_FACE_END, 0.0),
    ],
)
def test_face_weight_is_zero_at_each_top_and_toe_and_one_mid_face(depth: float, expected: float) -> None:
    assert expected == pytest.approx(float(face_weight(np.array([depth]))[0]))


def test_face_weight_stays_between_zero_and_one() -> None:
    weights = face_weight(np.arange(-FAR_OUTSIDE_DISTANCE, 2.0 * LOWER_FACE_END, PROFILE_SAMPLE_STEP / 10.0))

    assert [True, True] == [bool(np.min(weights) >= 0.0), bool(np.max(weights) <= 1.0)]


def test_face_weight_follows_a_taller_upper_bench_per_point() -> None:
    upper_benches = np.array([UPPER_BENCH, 2.0 * UPPER_BENCH])
    taller_upper_end = TERRACE_FACE_ROUNDING + 2.0 * UPPER_BENCH / TERRACE_FACE_SLOPE
    distances = -np.array([UPPER_FACE_END, taller_upper_end])

    result = TerraceProfile(TERRACE_FACE_SLOPE, RoundedRamp(TERRACE_FACE_ROUNDING)).face_weight(
        distances,
        full(distances, SHELF_MIN_WIDTH),
        upper_benches,
        full(distances, LOWER_BENCH),
    )

    np.testing.assert_allclose([0.0, 0.0], result, atol=FLOAT_TOLERANCE)


def terrace_coordinate(depths: FloatArray, upper_benches: FloatArray | None = None) -> FloatArray:
    distances = -np.asarray(depths, dtype=np.float64)
    return TerraceProfile(TERRACE_FACE_SLOPE, RoundedRamp(TERRACE_FACE_ROUNDING)).terrace_coordinate(
        distances,
        full(distances, SHELF_MIN_WIDTH),
        full(distances, UPPER_BENCH) if upper_benches is None else upper_benches,
        full(distances, LOWER_BENCH),
    )


@pytest.mark.parametrize(
    ("depth", "expected"),
    [
        (UPPER_FACE_START - TERRACE_FACE_ROUNDING, 0.0),
        (UPPER_FACE_MIDDLE_DEPTH, 0.5),
        (UPPER_FACE_END + TERRACE_FACE_ROUNDING, 1.0),
        (SHELF_MIDDLE_DEPTH, 1.5),
        (LOWER_FACE_START - TERRACE_FACE_ROUNDING, 2.0),
        (LOWER_FACE_MIDDLE_DEPTH, 2.5),
        (LOWER_FACE_END + TERRACE_FACE_ROUNDING, 3.0),
    ],
)
def test_terrace_coordinate_at_the_rounded_face_ends_and_the_middles(depth: float, expected: float) -> None:
    assert expected == pytest.approx(float(terrace_coordinate(np.array([depth]))[0]))


@pytest.mark.parametrize(
    ("depth", "expected"),
    [
        (-(UPPER_FACE_END + TERRACE_FACE_ROUNDING), -1.0),
        (
            LOWER_FACE_END + TERRACE_FACE_ROUNDING + (LOWER_FACE_END - LOWER_FACE_START + 2.0 * TERRACE_FACE_ROUNDING),
            4.0,
        ),
    ],
)
def test_terrace_coordinate_extrapolates_past_both_ends(depth: float, expected: float) -> None:
    assert expected == pytest.approx(float(terrace_coordinate(np.array([depth]))[0]))


def test_terrace_coordinate_rises_inwards() -> None:
    depths = np.arange(-FAR_OUTSIDE_DISTANCE, 2.0 * LOWER_FACE_END, PROFILE_SAMPLE_STEP)

    assert bool(np.all(np.diff(terrace_coordinate(depths)) > 0.0)) is True


def test_terrace_coordinate_follows_a_taller_upper_bench_per_point() -> None:
    taller_upper_end = TERRACE_FACE_ROUNDING + 2.0 * UPPER_BENCH / TERRACE_FACE_SLOPE
    depths = np.array([UPPER_FACE_END + TERRACE_FACE_ROUNDING, taller_upper_end + TERRACE_FACE_ROUNDING])

    result = terrace_coordinate(depths, np.array([UPPER_BENCH, 2.0 * UPPER_BENCH]))

    np.testing.assert_allclose([1.0, 1.0], result)


def edge_depths(depths: FloatArray, shelf_width: float) -> EdgeDepths:
    distances = -np.asarray(depths, dtype=np.float64)
    return TerraceProfile(TERRACE_FACE_SLOPE, RoundedRamp(TERRACE_FACE_ROUNDING)).edge_depths(
        distances,
        full(distances, shelf_width),
        full(distances, UPPER_BENCH),
        full(distances, LOWER_BENCH),
    )


@pytest.mark.parametrize("shelf_width", [SHELF_MIN_WIDTH, SHELF_MAX_WIDTH])
def test_edge_depths_measure_from_the_top_of_each_rounded_face(shelf_width: float) -> None:
    depths = np.array([-5.0, 0.0, 10.0, 22.0, 30.0])
    lower_top = UPPER_FACE_END + shelf_width - TERRACE_FACE_ROUNDING

    result = edge_depths(depths, shelf_width)

    np.testing.assert_allclose([depths, depths - lower_top], [result.upper, result.lower])


@pytest.mark.parametrize(("face", "expected"), [(UPPER_FACE_INDEX, 1.0), (LOWER_FACE_INDEX, 2.0)])
def test_edge_depths_face_picks_the_upper_or_lower_depths(face: int, expected: float) -> None:
    assert expected == EdgeDepths(np.array([1.0]), np.array([2.0])).face(face)[0]
