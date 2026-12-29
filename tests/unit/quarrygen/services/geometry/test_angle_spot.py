import math

import numpy as np
import pytest

from quarrygen.services.geometry.angle_spot import angle_spot_weight
from tests.constants.layout import FLOAT_TOLERANCE


def test_angle_spot_weight_is_one_at_the_spot_and_falls_to_one_over_e_at_its_spread() -> None:
    weights = angle_spot_weight(np.radians([30.0, 40.0, 20.0]), 30.0, 10.0)

    np.testing.assert_allclose([1.0, math.exp(-1.0), math.exp(-1.0)], weights)


@pytest.mark.parametrize("angle", [-720.0, -180.0, 0.0, 179.0, 180.0, 540.0])
def test_angle_spot_weight_wraps_round_the_circle(angle: float) -> None:
    angles = np.linspace(-math.pi, math.pi, 73)

    np.testing.assert_allclose(
        angle_spot_weight(angles, angle, 12.0),
        angle_spot_weight(angles + 2.0 * math.pi, angle + 360.0, 12.0),
        atol=FLOAT_TOLERANCE,
    )
    assert 1.0 == pytest.approx(float(angle_spot_weight(np.radians([angle]), angle + 360.0, 12.0)[0]))


@pytest.mark.parametrize("spread", [1e-3, 1.0, 180.0, 1e3])
def test_angle_spot_weight_stays_between_zero_and_one(spread: float) -> None:
    weights = angle_spot_weight(np.linspace(-9.0, 9.0, 361), 45.0, spread)

    assert (True, True) == (bool(np.all(weights >= 0.0)), bool(np.all(weights <= 1.0)))
