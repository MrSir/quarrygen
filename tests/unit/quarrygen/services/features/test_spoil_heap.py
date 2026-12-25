import dataclasses
import math

import numpy as np
import pytest

from quarrygen.constants import GEOMETRY_EPSILON
from quarrygen.services.features.spoil_heap import SpoilHeapFeature
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import LongSide, SpoilHeap
from quarrygen.services.profile.rounded_ramp import RoundedRamp
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.features import (
    BIKE_LENGTH,
    FEATURE_FLOOR_HEIGHT,
    FEATURE_GRID_SHAPE,
    FEATURE_RAY_STEP,
    FEATURE_SPOIL_SURFACE,
    HEAP_LONG_SIDE,
    HEAP_ROUNDING,
    HEAP_SLOPE_TOLERANCE,
    HEAP_TEST,
    HEAP_WRAP_LONG_SIDE,
)
from tests.constants.layout import FLOAT_TOLERANCE

ROUND_HEAP = SpoilHeap(*HEAP_TEST)
LONG_HEAP = dataclasses.replace(ROUND_HEAP, long_side=LongSide(*HEAP_LONG_SIDE))
SIDE = LongSide(*HEAP_LONG_SIDE)
BASE_RUN = ROUND_HEAP.height / ROUND_HEAP.slope
SIDE_RUN = ROUND_HEAP.height / SIDE.slope


def feature(heap: SpoilHeap, rounding: float = HEAP_ROUNDING) -> SpoilHeapFeature:
    return SpoilHeapFeature(heap, FEATURE_SPOIL_SURFACE, RoundedRamp(rounding), GridWindows(FEATURE_GRID_SHAPE))


def fall_line(angle_degrees: float, length: float) -> FloatArray:
    distances = np.arange(0.0, length, FEATURE_RAY_STEP)
    direction = np.array([math.cos(math.radians(angle_degrees)), math.sin(math.radians(angle_degrees))])
    return np.asarray(np.asarray(ROUND_HEAP.centre) + distances[:, np.newaxis] * direction, dtype=np.float64)


def longest_run(matches: BoolArray) -> int:
    best = 0
    run = 0
    for match in matches:
        run = run + 1 if match else 0
        best = max(best, run)
    return best


def grid() -> FloatArray:
    rows, columns = FEATURE_GRID_SHAPE
    return vertex_grid(columns - 1.0, rows - 1.0, 1.0)


def floor() -> FloatArray:
    return np.full(FEATURE_GRID_SHAPE, FEATURE_FLOOR_HEIGHT)


def test_runs_without_a_long_side_are_the_height_over_the_slope_all_round() -> None:
    angles = np.linspace(-math.pi, math.pi, 9)

    np.testing.assert_allclose(np.full(9, BASE_RUN), feature(ROUND_HEAP).runs(angles))


@pytest.mark.parametrize(
    ("side", "angle_degrees", "expected"),
    [
        (HEAP_LONG_SIDE, 0.0, SIDE_RUN),
        (HEAP_LONG_SIDE, 20.0, (BASE_RUN + SIDE_RUN) / 2.0),
        (HEAP_LONG_SIDE, -20.0, (BASE_RUN + SIDE_RUN) / 2.0),
        (HEAP_LONG_SIDE, 40.0, BASE_RUN),
        (HEAP_LONG_SIDE, 180.0, BASE_RUN),
        (HEAP_WRAP_LONG_SIDE, -170.0, (BASE_RUN + SIDE_RUN) / 2.0),
        (HEAP_WRAP_LONG_SIDE, 170.0, SIDE_RUN),
    ],
)
def test_runs_stretch_to_the_long_side_slope_round_its_angle(
    side: tuple[float, float, float], angle_degrees: float, expected: float
) -> None:
    heap = dataclasses.replace(ROUND_HEAP, long_side=LongSide(*side))

    result = feature(heap).runs(np.array([math.radians(angle_degrees)]))

    np.testing.assert_allclose([expected], result)


@pytest.mark.parametrize(
    ("heap", "expected"),
    [
        (ROUND_HEAP, ROUND_HEAP.top_radius + BASE_RUN + HEAP_ROUNDING),
        (LONG_HEAP, ROUND_HEAP.top_radius + SIDE_RUN + HEAP_ROUNDING),
    ],
)
def test_reach_covers_the_longest_run_and_the_rounding(heap: SpoilHeap, expected: float) -> None:
    assert expected == pytest.approx(feature(heap).reach())


def test_mound_without_rounding_is_flat_on_top_then_falls_at_the_slope() -> None:
    distances = np.array([0.0, ROUND_HEAP.top_radius, ROUND_HEAP.top_radius + 1.0, ROUND_HEAP.top_radius + BASE_RUN])
    points = np.asarray(ROUND_HEAP.centre) + distances[:, np.newaxis] * np.array([0.0, 1.0])

    result = feature(ROUND_HEAP, 0.0).mound(points)

    np.testing.assert_allclose(
        [ROUND_HEAP.height, ROUND_HEAP.height, ROUND_HEAP.height - ROUND_HEAP.slope, 0.0], result, atol=FLOAT_TOLERANCE
    )


def test_mound_is_zero_beyond_the_reach() -> None:
    heap = feature(LONG_HEAP)
    points = fall_line(0.0, 2.0 * heap.reach())
    distances = np.linalg.norm(points - np.asarray(ROUND_HEAP.centre), axis=-1)

    np.testing.assert_allclose(0.0, heap.mound(points)[distances >= heap.reach()], atol=FLOAT_TOLERANCE)


def test_mound_long_side_holds_its_slope_for_at_least_a_bike_length() -> None:
    points = fall_line(SIDE.angle_degrees, feature(LONG_HEAP).reach())

    slopes = -np.diff(feature(LONG_HEAP).mound(points)) / FEATURE_RAY_STEP

    assert longest_run(np.abs(slopes - SIDE.slope) <= HEAP_SLOPE_TOLERANCE) * FEATURE_RAY_STEP >= BIKE_LENGTH


def test_mound_away_from_the_long_side_falls_at_the_heap_slope() -> None:
    points = fall_line(SIDE.angle_degrees + 180.0, feature(LONG_HEAP).reach())

    slopes = -np.diff(feature(LONG_HEAP).mound(points)) / FEATURE_RAY_STEP

    assert float(np.max(slopes)) == pytest.approx(ROUND_HEAP.slope, abs=HEAP_SLOPE_TOLERANCE)


def test_apply_adds_the_mound_to_the_heights() -> None:
    heap = feature(LONG_HEAP)

    result = heap.apply(floor())

    np.testing.assert_allclose(floor() + heap.mound(grid()), result.heights, atol=FLOAT_TOLERANCE)


def test_apply_returns_an_area_named_after_the_heap() -> None:
    heap = feature(LONG_HEAP)

    result = heap.apply(floor())

    assert [(ROUND_HEAP.name, FEATURE_SPOIL_SURFACE)] == [(area.name, area.surface) for area in result.areas]
    np.testing.assert_array_equal(heap.mound(grid()) > GEOMETRY_EPSILON, result.areas[0].mask)


def test_apply_leaves_the_given_heights_unchanged() -> None:
    heights = floor()

    feature(ROUND_HEAP).apply(heights)

    np.testing.assert_allclose(floor(), heights)
