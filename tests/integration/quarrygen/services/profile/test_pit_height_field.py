import dataclasses
import math
from collections.abc import Callable

import numpy as np
import pytest

from quarrygen.constants import (
    HEIGHT_GRID_SPACING,
    LANDSCAPE_MAX_FACE_SLOPE,
    LOWER_FACE_INDEX,
    UPPER_FACE_INDEX,
)
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import QuarryLayout, Terrace
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.terrace_profile import EdgeDepths
from quarrygen.services.roads.road_network import heights_with_roads
from quarrygen.services.profile.pit_height_field import heights, pit_height_field
from tests.constants.geometry import NOISE_OTHER_SEED
from tests.constants.layout import CIRCLE_CENTRE, CIRCLE_MAP_SIZE, CIRCLE_RADIUS, RANDOM_POINT_COUNT, RANDOM_SEED
from tests.constants.terrain import (
    COARSE_HEIGHT_SPACING,
    DEEP_INSIDE_DEPTH,
    FACE_SLOPE_TOLERANCE,
    FAR_OUTSIDE_DISTANCE,
    FLOOR_FLATNESS_TOLERANCE,
    HEIGHT_TOLERANCE,
    NOISY_SHELF_RUN_SHARE,
    OUTLINE_DISTANCE_POINT_SPREAD,
    OUTLINE_DISTANCE_RANDOM_POINTS,
    OUTLINE_DISTANCE_SEEDS,
    PIT_FIELD_METHODS,
    RAY_ANGLE_STEP_DEGREES,
    RAY_LENGTH,
    RAY_SAMPLE_STEP,
    SHELF_MIDDLE_DEPTH,
    WIDE_SPOTS,
)


def terrace_of(layout: QuarryLayout) -> Terrace:
    assert layout.terrace is not None
    return layout.terrace


def rim_height(layout: QuarryLayout) -> float:
    terrace = terrace_of(layout)
    return terrace.floor_height + sum(terrace.bench_heights)


def shelf_height(layout: QuarryLayout) -> float:
    terrace = terrace_of(layout)
    return terrace.floor_height + terrace.bench_heights[1]


def ray_angles() -> FloatArray:
    return np.radians(np.arange(-180.0, 180.0, RAY_ANGLE_STEP_DEGREES))


def ring(depth: float) -> FloatArray:
    angles = ray_angles()
    return np.asarray(CIRCLE_CENTRE) + (CIRCLE_RADIUS - depth) * np.column_stack((np.cos(angles), np.sin(angles)))


def level_runs(layout: QuarryLayout, level: float) -> FloatArray:
    angles = ray_angles()
    reach = np.arange(0.0, RAY_LENGTH, RAY_SAMPLE_STEP)
    directions = np.column_stack((np.cos(angles), np.sin(angles)))
    points = np.asarray(CIRCLE_CENTRE) + reach[np.newaxis, :, np.newaxis] * directions[:, np.newaxis, :]
    on_level = np.abs(pit_height_field(layout).evaluate(points) - level) <= HEIGHT_TOLERANCE
    return np.array([longest_run(row) for row in on_level]) * RAY_SAMPLE_STEP


def longest_run(mask: BoolArray) -> int:
    edges = np.flatnonzero(np.diff(np.concatenate(([0], mask.astype(np.int64), [0]))))
    return max(0, int(np.max(edges[1::2] - edges[::2], initial=0)) - 1)


def cell_slopes(grid_heights: FloatArray) -> FloatArray:
    across = np.diff(grid_heights, axis=1)[:-1, :]
    along = np.diff(grid_heights, axis=0)[:, :-1]
    return np.asarray(np.hypot(across, along) / HEIGHT_GRID_SPACING, dtype=np.float64)


def cell_corners(grid_heights: FloatArray) -> FloatArray:
    return np.stack(
        (grid_heights[:-1, :-1], grid_heights[1:, :-1], grid_heights[:-1, 1:], grid_heights[1:, 1:]),
        axis=0,
    )


def upper_face_slopes(grid_heights: FloatArray, shelf: float) -> FloatArray:
    return cell_slopes(grid_heights)[cell_corners(grid_heights).min(axis=0) >= shelf - HEIGHT_TOLERANCE]


def lower_face_slopes(grid_heights: FloatArray, shelf: float) -> FloatArray:
    return cell_slopes(grid_heights)[cell_corners(grid_heights).max(axis=0) <= shelf + HEIGHT_TOLERANCE]


def test_heights_is_one_value_per_map_vertex(flat_quiet_heights: FloatArray) -> None:
    expected = (
        round(CIRCLE_MAP_SIZE[1] / HEIGHT_GRID_SPACING) + 1,
        round(CIRCLE_MAP_SIZE[0] / HEIGHT_GRID_SPACING) + 1,
    )

    assert expected == flat_quiet_heights.shape


def test_heights_rows_run_north_and_columns_run_east(
    terraced_layout: QuarryLayout,
    terraced_heights: FloatArray,
) -> None:
    rng = np.random.default_rng(RANDOM_SEED)
    rows = rng.integers(0, terraced_heights.shape[0], RANDOM_POINT_COUNT)
    columns = rng.integers(0, terraced_heights.shape[1], RANDOM_POINT_COUNT)
    points = np.column_stack((columns, rows)) * HEIGHT_GRID_SPACING

    np.testing.assert_allclose(pit_height_field(terraced_layout).evaluate(points), terraced_heights[rows, columns])


def test_heights_far_outside_is_the_ground_height(
    flat_quiet_layout: QuarryLayout,
    flat_quiet_heights: FloatArray,
    terraced_distances: FloatArray,
) -> None:
    outside = flat_quiet_heights[terraced_distances > FAR_OUTSIDE_DISTANCE]

    np.testing.assert_allclose(np.full_like(outside, rim_height(flat_quiet_layout)), outside)


def test_evaluate_on_the_shelf_is_the_rim_minus_one_bench(flat_quiet_layout: QuarryLayout) -> None:
    shelf = pit_height_field(flat_quiet_layout).evaluate(ring(SHELF_MIDDLE_DEPTH))
    expected = rim_height(flat_quiet_layout) - terrace_of(flat_quiet_layout).bench_heights[0]

    np.testing.assert_allclose(np.full_like(shelf, expected), shelf)


def test_heights_deep_inside_is_the_rim_minus_two_benches(
    flat_quiet_layout: QuarryLayout,
    flat_quiet_heights: FloatArray,
    terraced_distances: FloatArray,
) -> None:
    floor = flat_quiet_heights[terraced_distances < -DEEP_INSIDE_DEPTH]
    expected = rim_height(flat_quiet_layout) - sum(terrace_of(flat_quiet_layout).bench_heights)

    np.testing.assert_allclose(np.full_like(floor, expected), floor)


@pytest.mark.parametrize("face_slopes", [upper_face_slopes, lower_face_slopes])
def test_heights_steepest_step_on_each_face_is_the_face_slope(
    face_slopes: Callable[[FloatArray, float], FloatArray],
    flat_quiet_layout: QuarryLayout,
    flat_quiet_heights: FloatArray,
) -> None:
    steepest = float(np.max(face_slopes(flat_quiet_heights, shelf_height(flat_quiet_layout))))

    assert terrace_of(flat_quiet_layout).face_slope == pytest.approx(steepest, abs=FACE_SLOPE_TOLERANCE)


@pytest.mark.parametrize("face_slopes", [upper_face_slopes, lower_face_slopes])
def test_heights_steepest_step_with_the_tilt_fits_the_landscape(
    face_slopes: Callable[[FloatArray, float], FloatArray],
    tilted_quiet_layout: QuarryLayout,
    tilted_quiet_heights: FloatArray,
) -> None:
    steepest = float(np.max(face_slopes(tilted_quiet_heights, shelf_height(tilted_quiet_layout))))

    assert steepest <= LANDSCAPE_MAX_FACE_SLOPE


def test_evaluate_level_shelf_width_round_the_loop_is_within_the_shelf_widths(flat_quiet_layout: QuarryLayout) -> None:
    terrace = terrace_of(flat_quiet_layout)
    runs = level_runs(flat_quiet_layout, shelf_height(flat_quiet_layout)) + 2.0 * terrace.face_rounding

    assert [True, True] == [
        bool(np.min(runs) >= terrace.shelf_width.min_width - 2.0 * RAY_SAMPLE_STEP - HEIGHT_TOLERANCE),
        bool(np.max(runs) <= terrace.shelf_width.max_width + HEIGHT_TOLERANCE),
    ]


def test_evaluate_shelf_is_widest_at_a_wide_spot(flat_quiet_layout: QuarryLayout) -> None:
    terrace = terrace_of(flat_quiet_layout)
    runs = level_runs(flat_quiet_layout, shelf_height(flat_quiet_layout)) + 2.0 * terrace.face_rounding
    spot_ray = int(np.argmin(np.abs(ray_angles() - math.radians(WIDE_SPOTS[0][0]))))

    assert terrace.shelf_width.max_width == pytest.approx(float(runs[spot_ray]), abs=RAY_SAMPLE_STEP)


def test_evaluate_shelf_stays_level_at_one_height_with_the_tilt(tilted_quiet_layout: QuarryLayout) -> None:
    terrace = terrace_of(tilted_quiet_layout)
    runs = level_runs(tilted_quiet_layout, shelf_height(tilted_quiet_layout))
    tilt_hillside = tilted_quiet_layout.hillside
    assert tilt_hillside is not None
    shortest = (terrace.shelf_width.min_width - 2.0 * terrace.face_rounding) * (
        1.0 - tilt_hillside.grade / terrace.face_slope
    )

    assert float(np.min(runs)) >= shortest - 2.0 * RAY_SAMPLE_STEP


def test_evaluate_shelf_stays_level_with_the_tilt_and_the_noise(terraced_layout: QuarryLayout) -> None:
    terrace = terrace_of(terraced_layout)
    runs = level_runs(terraced_layout, shelf_height(terraced_layout))
    shortest = NOISY_SHELF_RUN_SHARE * (terrace.shelf_width.min_width - 2.0 * terrace.face_rounding)

    assert float(np.min(runs)) >= shortest


def test_heights_repeat_for_the_same_seeds(terraced_layout: QuarryLayout) -> None:
    np.testing.assert_array_equal(
        heights(terraced_layout, COARSE_HEIGHT_SPACING),
        heights(terraced_layout, COARSE_HEIGHT_SPACING),
    )


@pytest.mark.parametrize("layer", ["distance", "face"])
def test_heights_change_with_either_seed(layer: str, terraced_layout: QuarryLayout) -> None:
    edge_noise = terraced_layout.edge_noise
    assert edge_noise is not None
    reseeded = dataclasses.replace(getattr(edge_noise, layer), seed=NOISE_OTHER_SEED)
    other = dataclasses.replace(terraced_layout, edge_noise=dataclasses.replace(edge_noise, **{layer: reseeded}))

    assert (
        np.array_equal(heights(terraced_layout, COARSE_HEIGHT_SPACING), heights(other, COARSE_HEIGHT_SPACING)) is False
    )


def test_heights_floor_is_flat_with_the_tilt_and_the_noise(
    terraced_layout: QuarryLayout,
    terraced_heights: FloatArray,
    terraced_distances: FloatArray,
) -> None:
    floor = terraced_heights[terraced_distances < -DEEP_INSIDE_DEPTH]

    np.testing.assert_allclose(
        np.full_like(floor, terrace_of(terraced_layout).floor_height),
        floor,
        atol=FLOOR_FLATNESS_TOLERANCE,
    )


def test_evaluate_rim_rises_by_the_grade_times_the_distance_uphill(
    tilted_quiet_layout: QuarryLayout,
    terraced_polyline: FloatArray,
) -> None:
    hillside = tilted_quiet_layout.hillside
    assert hillside is not None
    uphill = np.asarray(hillside.uphill_direction) / np.linalg.norm(hillside.uphill_direction)
    along = terraced_polyline @ uphill
    expected = rim_height(tilted_quiet_layout) + hillside.grade * (along - np.min(along))

    np.testing.assert_allclose(expected, pit_height_field(tilted_quiet_layout).evaluate(terraced_polyline))


def test_evaluate_far_rim_is_higher_than_the_downhill_rim_by_the_tilt(
    tilted_quiet_layout: QuarryLayout,
    terraced_polyline: FloatArray,
) -> None:
    hillside = tilted_quiet_layout.hillside
    assert hillside is not None
    uphill = np.asarray(hillside.uphill_direction) / np.linalg.norm(hillside.uphill_direction)
    along = terraced_polyline @ uphill
    rim = pit_height_field(tilted_quiet_layout).evaluate(terraced_polyline)

    assert hillside.grade * float(np.ptp(along)) == pytest.approx(float(rim[np.argmax(along)] - rim[np.argmin(along)]))


def test_heights_face_noise_leaves_the_ground_and_the_floor_alone(
    terraced_heights: FloatArray,
    without_face_noise_heights: FloatArray,
    terraced_distances: FloatArray,
) -> None:
    flat = (terraced_distances > FAR_OUTSIDE_DISTANCE) | (terraced_distances < -DEEP_INSIDE_DEPTH)

    np.testing.assert_array_equal(without_face_noise_heights[flat], terraced_heights[flat])


def test_heights_face_noise_stays_within_its_amplitude_on_the_faces(
    terraced_layout: QuarryLayout,
    terraced_heights: FloatArray,
    without_face_noise_heights: FloatArray,
) -> None:
    edge_noise = terraced_layout.edge_noise
    assert edge_noise is not None
    change = np.abs(terraced_heights - without_face_noise_heights)

    assert [True, True] == [bool(np.max(change) > 0.0), bool(np.max(change) <= edge_noise.face.amplitude)]


def method_values(layout: QuarryLayout, method: str, points: FloatArray, *given: FloatArray) -> FloatArray:
    result = getattr(pit_height_field(layout), method)(points, *given)
    if isinstance(result, EdgeDepths):
        return np.stack((result.face(UPPER_FACE_INDEX), result.face(LOWER_FACE_INDEX)))
    return np.asarray(result)


def scattered_points(layout: QuarryLayout, seed: int) -> FloatArray:
    vertices = sample_outline(layout.outline)[:2]
    scattered = np.random.default_rng(seed).uniform(
        -OUTLINE_DISTANCE_POINT_SPREAD, OUTLINE_DISTANCE_POINT_SPREAD, (OUTLINE_DISTANCE_RANDOM_POINTS, 2)
    )
    return np.concatenate((scattered, vertices, vertices, np.zeros((1, 2))))


@pytest.mark.parametrize("seed", OUTLINE_DISTANCE_SEEDS)
@pytest.mark.parametrize("method", PIT_FIELD_METHODS)
def test_field_with_measured_outline_distances_is_bit_for_bit_the_same(
    method: str, seed: int, terraced_layout: QuarryLayout
) -> None:
    points = scattered_points(terraced_layout, seed)
    distances = pit_height_field(terraced_layout).outline_distances(points)

    np.testing.assert_array_equal(
        method_values(terraced_layout, method, points),
        method_values(terraced_layout, method, points, distances),
    )


@pytest.mark.parametrize("shape", [(1, 2), (5, 7, 2)])
@pytest.mark.parametrize("method", PIT_FIELD_METHODS)
def test_field_takes_outline_distances_shaped_like_its_points(
    method: str, shape: tuple[int, ...], build_layout: QuarryLayout
) -> None:
    points = np.random.default_rng(RANDOM_SEED).uniform(0.0, build_layout.map_size.width, shape)
    distances = pit_height_field(build_layout).outline_distances(points)

    np.testing.assert_array_equal(
        method_values(build_layout, method, points), method_values(build_layout, method, points, distances)
    )


def test_heights_with_measured_outline_distances_are_bit_for_bit_the_same(build_layout: QuarryLayout) -> None:
    grid = vertex_grid(build_layout.map_size.width, build_layout.map_size.depth, COARSE_HEIGHT_SPACING)
    distances = pit_height_field(build_layout).outline_distances(grid)

    np.testing.assert_array_equal(
        heights(build_layout, COARSE_HEIGHT_SPACING), heights(build_layout, COARSE_HEIGHT_SPACING, distances)
    )
    np.testing.assert_array_equal(
        heights_with_roads(build_layout, COARSE_HEIGHT_SPACING),
        heights_with_roads(build_layout, COARSE_HEIGHT_SPACING, outline_distances=distances),
    )
