import numpy as np

from quarrygen.services.geometry.falloff import cosine_falloff
from tests.constants.features import FALLOFF_FRACTIONS, FALLOFF_VALUES
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.terrain import RAMP_ROUNDINGS


def test_cosine_falloff_is_one_at_zero_half_midway_and_zero_from_one_clamped_outside() -> None:
    np.testing.assert_allclose(FALLOFF_VALUES, cosine_falloff(np.asarray(FALLOFF_FRACTIONS)), atol=FLOAT_TOLERANCE)


def test_cosine_falloff_is_symmetric_about_the_middle() -> None:
    fractions = np.asarray(RAMP_ROUNDINGS) / 3.0

    np.testing.assert_allclose(1.0 - cosine_falloff(fractions), cosine_falloff(1.0 - fractions), atol=FLOAT_TOLERANCE)


def test_cosine_falloff_never_rises() -> None:
    values = cosine_falloff(np.linspace(-1.0, 2.0, 301))

    assert bool(np.all(np.diff(values) <= FLOAT_TOLERANCE)) is True
