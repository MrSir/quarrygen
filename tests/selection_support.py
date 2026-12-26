from collections.abc import Sequence

import pytest

from tests.constants.selection import PICK_SHARE_TOLERANCE


def assert_shares(names: list[str], expected_names: Sequence[str], weights: Sequence[float]) -> None:
    largest = max(weights)
    total = sum(weight / largest for weight in weights)
    for name, weight in zip(expected_names, weights, strict=True):
        assert weight / largest / total == pytest.approx(names.count(name) / len(names), abs=PICK_SHARE_TOLERANCE)
