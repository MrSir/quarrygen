import numpy as np

from quarrygen.services.features.start_pad import StartPadFeature
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import StartPad
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.features import FEATURE_GRID_SHAPE, PAD_FLATNESS_TOLERANCE, PAD_PLANE_GRADE, PAD_TEST
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.terrain import COARSE_HEIGHT_SPACING

PAD = StartPad(*PAD_TEST)


def points(spacing: float = 1.0) -> FloatArray:
    rows, columns = FEATURE_GRID_SHAPE
    return vertex_grid((columns - 1.0) * spacing, (rows - 1.0) * spacing, spacing)


def sloping_ground(spacing: float = 1.0) -> FloatArray:
    grid = points(spacing)
    return np.asarray(PAD_PLANE_GRADE[0] * grid[..., 0] + PAD_PLANE_GRADE[1] * grid[..., 1], dtype=np.float64)


def radii(spacing: float = 1.0) -> FloatArray:
    return np.asarray(np.linalg.norm(points(spacing) - np.asarray(PAD.centre), axis=-1), dtype=np.float64)


def feature(spacing: float = 1.0) -> StartPadFeature:
    return StartPadFeature(PAD, GridWindows(FEATURE_GRID_SHAPE, spacing), spacing)


def centre_height() -> float:
    return PAD_PLANE_GRADE[0] * PAD.centre[0] + PAD_PLANE_GRADE[1] * PAD.centre[1]


def test_weights_are_one_on_the_pad_and_fall_to_zero_over_the_blend() -> None:
    distances = np.array([0.0, PAD.radius, PAD.radius + PAD.blend / 2.0, PAD.radius + PAD.blend, 100.0])

    np.testing.assert_allclose([1.0, 1.0, 0.5, 0.0, 0.0], feature().weights(distances), atol=FLOAT_TOLERANCE)


def test_apply_flattens_the_pad_within_tolerance() -> None:
    result = feature().apply(sloping_ground())

    assert float(np.ptp(result.heights[radii() <= PAD.radius])) <= PAD_FLATNESS_TOLERANCE


def test_apply_levels_the_pad_at_the_ground_height_at_its_centre() -> None:
    result = feature().apply(sloping_ground())

    np.testing.assert_allclose(centre_height(), result.heights[radii() <= PAD.radius], atol=FLOAT_TOLERANCE)


def test_apply_samples_the_centre_height_at_the_grid_spacing() -> None:
    result = feature(COARSE_HEIGHT_SPACING).apply(sloping_ground(COARSE_HEIGHT_SPACING))

    np.testing.assert_allclose(
        centre_height(), result.heights[radii(COARSE_HEIGHT_SPACING) <= PAD.radius], atol=FLOAT_TOLERANCE
    )


def test_apply_leaves_the_ground_beyond_the_blend_unchanged() -> None:
    beyond = radii() >= PAD.radius + PAD.blend

    result = feature().apply(sloping_ground())

    np.testing.assert_allclose(sloping_ground()[beyond], result.heights[beyond], atol=FLOAT_TOLERANCE)


def test_apply_returns_the_pad_disc_as_its_area() -> None:
    result = feature().apply(sloping_ground())

    assert [("start_pad", PAD.surface)] == [(area.name, area.surface) for area in result.areas]
    np.testing.assert_array_equal(radii() <= PAD.radius, result.areas[0].mask)
