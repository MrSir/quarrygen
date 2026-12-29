import math

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import ShelfWidth, WideSpot
from quarrygen.services.profile.shelf_width_profile import ShelfWidthProfile
from tests.constants.geometry import NOISE_SHAPE
from tests.constants.terrain import (
    ANGLE_SAMPLE_COUNT,
    SHELF_MAX_WIDTH,
    SHELF_MIN_WIDTH,
    SINGLE_WIDE_SPOT,
    WIDE_SPOTS,
    WRAP_TEST_ANGLES,
    WRAP_WIDE_SPOT,
)


def profile(*spots: tuple[float, float]) -> ShelfWidthProfile:
    return ShelfWidthProfile(ShelfWidth(SHELF_MIN_WIDTH, SHELF_MAX_WIDTH, tuple(WideSpot(*spot) for spot in spots)))


def loop_angles() -> FloatArray:
    return np.linspace(-math.pi, math.pi, ANGLE_SAMPLE_COUNT)


@pytest.mark.parametrize("angle_degrees", [spot[0] for spot in WIDE_SPOTS])
def test_evaluate_is_the_maximum_at_each_wide_spot(angle_degrees: float) -> None:
    assert SHELF_MAX_WIDTH == pytest.approx(float(profile(*WIDE_SPOTS).evaluate(np.radians([angle_degrees]))[0]))


def test_evaluate_stays_between_the_minimum_and_maximum_round_the_loop() -> None:
    widths = profile(*WIDE_SPOTS).evaluate(loop_angles())

    assert [True, True] == [bool(np.min(widths) >= SHELF_MIN_WIDTH), bool(np.max(widths) <= SHELF_MAX_WIDTH)]


def test_evaluate_adds_the_extra_width_of_each_spot_on_top_of_the_maximum() -> None:
    spots = (WideSpot(0.0, 10.0, 6.5), WideSpot(0.0, 10.0, 2.0), WideSpot(180.0, 10.0))
    widths = ShelfWidthProfile(ShelfWidth(SHELF_MIN_WIDTH, SHELF_MAX_WIDTH, spots)).evaluate(
        np.radians([0.0, 90.0, 180.0, 360.0])
    )

    assert [SHELF_MAX_WIDTH + 8.5, SHELF_MIN_WIDTH, SHELF_MAX_WIDTH, SHELF_MAX_WIDTH + 8.5] == pytest.approx(widths)


def test_evaluate_without_wide_spots_is_the_minimum_everywhere() -> None:
    np.testing.assert_allclose(np.full(ANGLE_SAMPLE_COUNT, SHELF_MIN_WIDTH), profile().evaluate(loop_angles()))


def test_evaluate_is_the_minimum_opposite_a_narrow_wide_spot() -> None:
    opposite = np.radians([SINGLE_WIDE_SPOT[0] + 180.0])

    assert SHELF_MIN_WIDTH == pytest.approx(float(profile(SINGLE_WIDE_SPOT).evaluate(opposite)[0]))


def test_evaluate_is_periodic() -> None:
    angles = loop_angles()

    np.testing.assert_allclose(
        profile(*WIDE_SPOTS).evaluate(angles),
        profile(*WIDE_SPOTS).evaluate(angles + 2.0 * math.pi),
    )


def test_evaluate_wraps_a_wide_spot_across_the_half_turn() -> None:
    widths = profile(WRAP_WIDE_SPOT).evaluate(np.radians(WRAP_TEST_ANGLES))

    assert float(widths[1]) == pytest.approx(float(widths[0]))


def test_evaluate_is_smooth_round_the_loop() -> None:
    angles = loop_angles()
    step = float(angles[1] - angles[0])
    widths = profile(*WIDE_SPOTS).evaluate(angles)
    largest_jump = float(np.max(np.abs(np.diff(widths))))

    assert largest_jump <= (SHELF_MAX_WIDTH - SHELF_MIN_WIDTH) * step / math.radians(
        min(spot[1] for spot in WIDE_SPOTS)
    )


def test_evaluate_keeps_the_angle_shape() -> None:
    assert NOISE_SHAPE == profile(*WIDE_SPOTS).evaluate(np.zeros(NOISE_SHAPE)).shape
