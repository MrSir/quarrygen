from unittest.mock import MagicMock

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import OUTLINE_SAMPLE_SPACING, SPLINE_LENGTH_OVERSAMPLING
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.outline.outline_sampler import OutlineSampler, sample_outline
from tests.constants import (
    FLOAT_TOLERANCE,
    UNEVEN_SPACING,
    UNEVEN_SPACING_SPAN_COUNT,
    UNIT_SQUARE_SIDE,
)

OUTLINE_SAMPLER = "quarrygen.services.outline.outline_sampler"


@pytest.fixture
def straight_spline(square_points: FloatArray, mocker: pytest_mock.MockerFixture) -> MagicMock:
    def evaluate(segment: int, fractions: FloatArray) -> FloatArray:
        start = square_points[segment]
        end = square_points[(segment + 1) % len(square_points)]
        return start + np.asarray(fractions)[:, np.newaxis] * (end - start)

    spline = mocker.MagicMock()
    spline.segment_count = len(square_points)
    spline.control_points = square_points
    spline.evaluate.side_effect = evaluate
    return spline


def edge_lengths(polyline: FloatArray) -> FloatArray:
    return np.linalg.norm(np.diff(polyline, axis=0), axis=1)


def test_sample_closes_the_polyline(straight_spline: MagicMock, square_points: FloatArray) -> None:
    polyline = OutlineSampler().sample(straight_spline)

    np.testing.assert_array_equal(square_points[0], polyline[0])
    np.testing.assert_array_equal(square_points[0], polyline[-1])


def test_sample_keeps_every_control_point_as_a_vertex(straight_spline: MagicMock, square_points: FloatArray) -> None:
    polyline = OutlineSampler().sample(straight_spline)
    span_count = int(UNIT_SQUARE_SIDE / OUTLINE_SAMPLE_SPACING)

    np.testing.assert_allclose(square_points, polyline[:-1:span_count], atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize(
    ("spacing", "span_count"),
    [
        (OUTLINE_SAMPLE_SPACING, int(UNIT_SQUARE_SIDE / OUTLINE_SAMPLE_SPACING)),
        (UNEVEN_SPACING, UNEVEN_SPACING_SPAN_COUNT),
        (UNIT_SQUARE_SIDE * 3.0, 1),
    ],
)
def test_sample_spaces_vertices_evenly(spacing: float, span_count: int, straight_spline: MagicMock) -> None:
    polyline = OutlineSampler(spacing).sample(straight_spline)

    assert (4 * span_count + 1, 2) == polyline.shape
    np.testing.assert_allclose(
        np.full(4 * span_count, UNIT_SQUARE_SIDE / span_count),
        edge_lengths(polyline),
        atol=FLOAT_TOLERANCE,
    )


def test_sample_evaluates_with_the_oversampling(straight_spline: MagicMock) -> None:
    OutlineSampler(UNIT_SQUARE_SIDE * 3.0, SPLINE_LENGTH_OVERSAMPLING).sample(straight_spline)

    coarse_fractions = straight_spline.evaluate.call_args_list[0].args[1]
    dense_fractions = straight_spline.evaluate.call_args_list[1].args[1]
    assert 3 * len(straight_spline.control_points) == straight_spline.evaluate.call_count
    np.testing.assert_allclose(np.linspace(0.0, 1.0, SPLINE_LENGTH_OVERSAMPLING + 1), coarse_fractions)
    np.testing.assert_allclose(np.linspace(0.0, 1.0, SPLINE_LENGTH_OVERSAMPLING + 1), dense_fractions)


def test_sample_outline(square_points: FloatArray, mocker: pytest_mock.MockerFixture) -> None:
    sampler_class = mocker.patch(f"{OUTLINE_SAMPLER}.OutlineSampler")
    spline_class = mocker.patch(f"{OUTLINE_SAMPLER}.ClosedCatmullRomSpline")

    result = sample_outline([(float(x), float(y)) for x, y in square_points], UNEVEN_SPACING)

    sampler_class.assert_called_once_with(UNEVEN_SPACING)
    np.testing.assert_array_equal(square_points, spline_class.call_args.args[0])
    assert np.float64 == spline_class.call_args.args[0].dtype
    sampler_class.return_value.sample.assert_called_once_with(spline_class.return_value)
    assert sampler_class.return_value.sample.return_value == result


def test_sample_outline_uses_the_default_spacing(square_points: FloatArray, mocker: pytest_mock.MockerFixture) -> None:
    sampler_class = mocker.patch(f"{OUTLINE_SAMPLER}.OutlineSampler")
    spline_class = mocker.patch(f"{OUTLINE_SAMPLER}.ClosedCatmullRomSpline")

    sample_outline([(float(x), float(y)) for x, y in square_points])

    sampler_class.assert_called_once_with(OUTLINE_SAMPLE_SPACING)
    spline_class.assert_called_once()
