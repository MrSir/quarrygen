import numpy as np
import pytest

from quarrygen.services.geometry.arrays import Int64Array
from quarrygen.services.geometry.lattice_hash import LatticeHash

MEAN_TOLERANCE = 0.02


def cells() -> tuple[Int64Array, Int64Array]:
    rows, columns = np.indices((100, 100), dtype=np.int64)
    return rows.ravel() - 50, columns.ravel() - 50


@pytest.mark.parametrize("seed", [-(2**70), -1, 0, 1, 2**70])
def test_unit_is_spread_evenly_from_zero_to_below_one(seed: int) -> None:
    values = LatticeHash(seed).unit(*cells())

    assert bool(np.all((values >= 0.0) & (values < 1.0))) is True
    assert 0.5 == pytest.approx(float(np.mean(values)), abs=MEAN_TOLERANCE)


def test_unit_is_the_same_for_the_same_seed_and_differs_for_another() -> None:
    first, again, other = (LatticeHash(seed).unit(*cells()) for seed in (3, 3, 4))

    np.testing.assert_array_equal(first, again)
    assert bool(np.mean(first == other) < MEAN_TOLERANCE) is True


def test_signed_is_the_unit_value_from_minus_one_to_one() -> None:
    lattice = LatticeHash(3)

    np.testing.assert_allclose(2.0 * lattice.unit(*cells()) - 1.0, lattice.signed(*cells()))
