import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.profile.rounded_ramp import RoundedRamp
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.terrain import (
    DERIVATIVE_STEP,
    DERIVATIVE_TOLERANCE,
    FINE_SAMPLE_STEP,
    RAMP_END,
    RAMP_ROUNDING,
    RAMP_ROUNDINGS,
    RAMP_START,
)


def evaluate(ramp: RoundedRamp, positions: FloatArray) -> FloatArray:
    return ramp.evaluate(positions, np.full_like(positions, RAMP_START), np.full_like(positions, RAMP_END))


def fine_positions() -> FloatArray:
    return np.arange(RAMP_START - 2.0 * RAMP_END, 3.0 * RAMP_END, FINE_SAMPLE_STEP)


def test_rounding() -> None:
    assert RAMP_ROUNDING == RoundedRamp(RAMP_ROUNDING).rounding


def test_evaluate_without_rounding_is_the_clipped_linear_ramp() -> None:
    positions = np.array([RAMP_START - 1.0, RAMP_START, (RAMP_START + RAMP_END) / 2.0, RAMP_END, RAMP_END + 1.0])

    np.testing.assert_allclose([0.0, 0.0, 0.5, 1.0, 1.0], evaluate(RoundedRamp(0.0), positions))


def test_evaluate_is_zero_above_the_rounded_top() -> None:
    positions = np.linspace(RAMP_START - 3.0 * RAMP_ROUNDING, RAMP_START - RAMP_ROUNDING, 9)

    np.testing.assert_allclose(np.zeros_like(positions), evaluate(RoundedRamp(RAMP_ROUNDING), positions))


def test_evaluate_is_one_below_the_rounded_toe() -> None:
    positions = np.linspace(RAMP_END + RAMP_ROUNDING, RAMP_END + 3.0 * RAMP_ROUNDING, 9)

    np.testing.assert_allclose(np.ones_like(positions), evaluate(RoundedRamp(RAMP_ROUNDING), positions))


def test_evaluate_is_linear_between_the_rounded_ends() -> None:
    positions = np.linspace(RAMP_START + RAMP_ROUNDING, RAMP_END - RAMP_ROUNDING, 9)
    expected = (positions - RAMP_START) / (RAMP_END - RAMP_START)

    np.testing.assert_allclose(expected, evaluate(RoundedRamp(RAMP_ROUNDING), positions))


@pytest.mark.parametrize("rounding", RAMP_ROUNDINGS)
def test_evaluate_is_half_at_the_middle(rounding: float) -> None:
    middle = np.array([(RAMP_START + RAMP_END) / 2.0])

    np.testing.assert_allclose([0.5], evaluate(RoundedRamp(rounding), middle))


@pytest.mark.parametrize("rounding", RAMP_ROUNDINGS)
def test_evaluate_is_never_steeper_than_the_linear_ramp(rounding: float) -> None:
    steps = np.diff(evaluate(RoundedRamp(rounding), fine_positions())) / FINE_SAMPLE_STEP

    assert float(np.max(steps)) <= 1.0 / (RAMP_END - RAMP_START) + FLOAT_TOLERANCE


@pytest.mark.parametrize("rounding", RAMP_ROUNDINGS)
def test_evaluate_never_falls(rounding: float) -> None:
    assert float(np.min(np.diff(evaluate(RoundedRamp(rounding), fine_positions())))) >= -FLOAT_TOLERANCE


@pytest.mark.parametrize("rounding", RAMP_ROUNDINGS)
def test_evaluate_stays_between_zero_and_one(rounding: float) -> None:
    values = evaluate(RoundedRamp(rounding), fine_positions())

    assert (0.0, 1.0) == (pytest.approx(float(np.min(values))), pytest.approx(float(np.max(values))))


@pytest.mark.parametrize("edge", [RAMP_START - RAMP_ROUNDING, RAMP_END + RAMP_ROUNDING])
def test_evaluate_meets_the_flat_ground_without_a_kink(edge: float) -> None:
    positions = np.array([edge - DERIVATIVE_STEP, edge, edge + DERIVATIVE_STEP])
    values = evaluate(RoundedRamp(RAMP_ROUNDING), positions)

    np.testing.assert_allclose([0.0, 0.0], np.diff(values) / DERIVATIVE_STEP, atol=DERIVATIVE_TOLERANCE)


def test_evaluate_takes_a_start_and_end_per_position() -> None:
    positions = np.array([RAMP_START, RAMP_START + 10.0])
    starts = positions - 1.0
    ends = positions + 1.0

    np.testing.assert_allclose([0.5, 0.5], RoundedRamp(0.0).evaluate(positions, starts, ends))
