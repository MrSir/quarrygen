import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.walls.broken_crest import BrokenCrest
from tests.constants.walls import (
    CREST_BLOCK,
    CREST_BLOCKS,
    CREST_BREAK,
    CREST_CHIP_SHARE,
    CREST_LOOP,
    CREST_MEAN_BLOCK,
    CREST_SEEDS,
    CREST_STATION_COUNT,
    CREST_WHOLE_SHARE,
    RELIEF_TOLERANCE,
    WALL_SEEDS,
)

STATIONS = np.linspace(0.0, CREST_LOOP, CREST_STATION_COUNT)


def drops(seed: int = 1, depth: float = CREST_BREAK, block: float = CREST_BLOCK) -> FloatArray:
    return BrokenCrest(seed, depth, block, CREST_LOOP).drops(STATIONS)


@pytest.mark.parametrize("block", CREST_BLOCKS)
@pytest.mark.parametrize("seed", WALL_SEEDS)
def test_drops_stay_between_zero_and_the_break(seed: int, block: float) -> None:
    found = drops(seed, block=block)

    assert bool(np.all((found >= 0.0) & (found <= CREST_BREAK))) is True
    assert found.shape == STATIONS.shape


def test_drops_are_zero_without_a_break() -> None:
    np.testing.assert_array_equal(0.0, drops(depth=0.0))


@pytest.mark.parametrize("seed", range(CREST_SEEDS))
def test_some_blocks_are_missing_and_the_others_only_chipped(seed: int) -> None:
    found = drops(seed)
    whole = float(np.mean(found <= CREST_CHIP_SHARE * CREST_BREAK))

    assert CREST_WHOLE_SHARE[0] <= whole <= CREST_WHOLE_SHARE[1]
    assert np.max(found) > (1.0 - CREST_CHIP_SHARE) * CREST_BREAK


def test_missing_blocks_are_about_as_long_as_asked() -> None:
    lengths = []
    for seed in range(CREST_SEEDS):
        missing = (drops(seed) > CREST_CHIP_SHARE * CREST_BREAK).astype(np.int8)
        starts = np.count_nonzero(np.diff(missing) == 1)
        lengths.append(float(np.mean(missing)) * CREST_LOOP / starts)

    assert CREST_MEAN_BLOCK[0] <= float(np.mean(lengths)) <= CREST_MEAN_BLOCK[1]


@pytest.mark.parametrize("block", CREST_BLOCKS)
def test_drops_repeat_after_the_loop(block: float) -> None:
    crest = BrokenCrest(4, CREST_BREAK, block, CREST_LOOP)
    inner = np.linspace(0.013, CREST_LOOP - 0.013, 997)

    np.testing.assert_allclose(crest.drops(inner), crest.drops(inner + CREST_LOOP), atol=RELIEF_TOLERANCE)


def test_drops_are_the_same_for_the_same_seed_and_differ_for_another() -> None:
    np.testing.assert_array_equal(drops(3), drops(3))
    assert np.array_equal(drops(3), drops(4)) is False
