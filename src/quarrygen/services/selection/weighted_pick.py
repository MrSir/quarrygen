import random
from collections.abc import Sequence
from typing import Protocol, TypeVar


class Weighted(Protocol):
    @property
    def weight(self) -> float: ...


WeightedItem = TypeVar("WeightedItem", bound=Weighted)


def pick_weighted(generator: random.Random, items: Sequence[WeightedItem]) -> WeightedItem:
    largest = max(item.weight for item in items)
    return generator.choices(items, [item.weight / largest for item in items])[0]
