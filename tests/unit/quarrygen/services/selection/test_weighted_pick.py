import dataclasses
import random

import pytest

from quarrygen.services.selection.weighted_pick import pick_weighted
from tests.constants.selection import (
    PICK_COUNT,
    PICK_SEEDS,
    PICK_UNUSABLE_WEIGHTS,
    PICK_WEIGHT_MAGNITUDES,
    PICK_WEIGHT_SETS,
    PICK_WEIGHTS,
)
from tests.selection_support import assert_shares


@dataclasses.dataclass(frozen=True)
class Item:
    name: str
    weight: float


def items(weights: tuple[float, ...]) -> tuple[Item, ...]:
    return tuple(Item(str(index), weight) for index, weight in enumerate(weights))


def picks(weights: tuple[float, ...], seed: int) -> list[str]:
    generator = random.Random(seed)
    values = items(weights)
    return [pick_weighted(generator, values).name for _ in range(PICK_COUNT)]


def names(weights: tuple[float, ...]) -> list[str]:
    return [item.name for item in items(weights)]


@pytest.mark.parametrize("weights", PICK_WEIGHT_SETS)
def test_pick_weighted_gives_each_item_its_share(weights: tuple[float, ...]) -> None:
    assert_shares(picks(weights, 1), names(weights), weights)


@pytest.mark.parametrize("magnitude", PICK_WEIGHT_MAGNITUDES)
def test_pick_weighted_shares_equal_weights_at_any_magnitude(magnitude: float) -> None:
    weights = (magnitude, magnitude)

    assert_shares(picks(weights, 1), names(weights), weights)


@pytest.mark.parametrize("seed", range(PICK_SEEDS))
def test_pick_weighted_keeps_the_shares_for_any_seed(seed: int) -> None:
    assert_shares(picks(PICK_WEIGHTS, seed), names(PICK_WEIGHTS), PICK_WEIGHTS)


@pytest.mark.parametrize("seed", range(PICK_SEEDS))
def test_pick_weighted_picks_the_same_for_the_same_seed(seed: int) -> None:
    values = items(PICK_WEIGHTS)

    assert pick_weighted(random.Random(seed), values) is pick_weighted(random.Random(seed), values)


def test_pick_weighted_never_picks_a_weight_of_zero() -> None:
    assert "1" not in picks((1.0, 0.0, 1.0), 1)


def test_pick_weighted_refuses_no_items() -> None:
    with pytest.raises(ValueError, match="empty"):
        pick_weighted(random.Random(1), ())


@pytest.mark.parametrize("weights", PICK_UNUSABLE_WEIGHTS)
def test_pick_weighted_refuses_a_weight_that_is_not_finite(weights: tuple[float, ...]) -> None:
    with pytest.raises(ValueError, match="finite"):
        pick_weighted(random.Random(1), items(weights))


def test_assert_shares_fails_on_shares_that_miss_the_weights() -> None:
    with pytest.raises(AssertionError):
        assert_shares(["0"] * PICK_COUNT, ("0", "1"), (1.0, 1.0))
