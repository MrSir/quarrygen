import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from tests.constants.geometry import GRID_SPACING, LINEAR_FIELD_COEFFICIENTS, SAMPLER_HEIGHTS, SAMPLER_POINTS
from tests.constants.layout import FLOAT_TOLERANCE


def sampler() -> GridSampler:
    return GridSampler(np.array(SAMPLER_HEIGHTS), GRID_SPACING)


def linear_field(points: FloatArray) -> FloatArray:
    across, along, base = LINEAR_FIELD_COEFFICIENTS
    return np.asarray(across * points[..., 0] + along * points[..., 1] + base, dtype=np.float64)


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((0.0, 0.0), 0.0),
        ((2.0, 0.0), 1.0),
        ((4.0, 0.0), 4.0),
        ((0.0, 2.0), 2.0),
        ((2.0, 2.0), 5.0),
        ((4.0, 2.0), 9.0),
    ],
)
def test_sample_at_a_vertex_is_its_height(point: tuple[float, float], expected: float) -> None:
    assert expected == pytest.approx(float(sampler().sample(np.array([point]))[0]))


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((1.0, 1.0), 2.0),
        ((3.0, 1.0), 4.75),
        ((1.0, 0.0), 0.5),
        ((4.0, 1.0), 6.5),
        ((3.5, 0.5), 3.25 * 0.75 + 8.0 * 0.25),
    ],
)
def test_sample_inside_a_cell_is_bilinear(point: tuple[float, float], expected: float) -> None:
    assert expected == pytest.approx(float(sampler().sample(np.array([point]))[0]))


def test_sample_reproduces_a_linear_field_exactly() -> None:
    xs, ys = np.meshgrid(np.arange(5) * GRID_SPACING, np.arange(4) * GRID_SPACING)
    heights = linear_field(np.stack([xs, ys], axis=-1))
    points = np.array(SAMPLER_POINTS)

    np.testing.assert_allclose(
        linear_field(points), GridSampler(heights, GRID_SPACING).sample(points), atol=FLOAT_TOLERANCE
    )


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((-5.0, -5.0), 0.0),
        ((-5.0, 1.0), 1.0),
        ((100.0, -3.0), 4.0),
        ((100.0, 1.0), 6.5),
        ((1.0, 100.0), 3.5),
        ((100.0, 100.0), 9.0),
    ],
)
def test_sample_outside_the_grid_is_clamped_to_its_edge(point: tuple[float, float], expected: float) -> None:
    assert expected == pytest.approx(float(sampler().sample(np.array([point]))[0]))


def test_sample_keeps_the_shape_of_the_points() -> None:
    points = np.array([[[0.0, 0.0], [1.0, 1.0]], [[4.0, 2.0], [3.0, 1.0]]])

    np.testing.assert_allclose([[0.0, 2.0], [9.0, 4.75]], sampler().sample(points))


def test_sample_on_a_single_row_grid_interpolates_along_it() -> None:
    sampled = GridSampler(np.array([[1.0, 3.0]]), GRID_SPACING).sample(np.array([[1.0, 7.0], [5.0, 0.0]]))

    np.testing.assert_allclose([2.0, 3.0], sampled)


def test_sample_uses_the_spacing() -> None:
    heights = np.array(SAMPLER_HEIGHTS)

    np.testing.assert_allclose([5.0, 2.0], GridSampler(heights, 1.0).sample(np.array([[1.0, 1.0], [0.5, 0.5]])))
