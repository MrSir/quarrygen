import math
import random

import numpy as np
import pytest

from quarrygen.services.rocks.rock_spacing import RockSpacing
from tests.constants.rocks import (
    ROCK_SPACING_CASES,
    ROCK_SPACING_HALF_WIDTH,
    ROCK_SPACING_LARGEST,
    ROCK_SPACING_POINTS,
    ROCK_SPACING_SEEDS,
    ROCK_SPACING_SHARES,
)


def test_an_empty_ground_has_room_everywhere() -> None:
    assert RockSpacing(ROCK_SPACING_LARGEST).allows(np.array([-3.0, 700.0]), ROCK_SPACING_LARGEST)


@pytest.mark.parametrize("angle", range(0, 360, 30))
@pytest.mark.parametrize(("share", "allowed"), ROCK_SPACING_SHARES)
@pytest.mark.parametrize(("centre", "placed", "size"), ROCK_SPACING_CASES)
def test_two_rocks_need_half_their_sizes_between_their_centres(
    centre: tuple[float, float], placed: float, size: float, share: float, allowed: bool, angle: int
) -> None:
    spacing = RockSpacing(ROCK_SPACING_LARGEST)
    spacing.add(np.array(centre), placed)
    turn = math.radians(angle)
    distance = share * (placed + size) / 2.0

    result = spacing.allows(np.array(centre) + distance * np.array([math.cos(turn), math.sin(turn)]), size)

    assert allowed == result


def test_rocks_that_just_touch_are_allowed() -> None:
    spacing = RockSpacing(ROCK_SPACING_LARGEST)
    spacing.add(np.array([1.0, 1.0]), 2.0)

    assert spacing.allows(np.array([2.5, 1.0]), 1.0)


def test_asking_for_room_takes_none() -> None:
    spacing = RockSpacing(ROCK_SPACING_LARGEST)

    assert spacing.allows(np.array([1.0, 1.0]), 1.0)
    assert spacing.allows(np.array([1.0, 1.0]), 1.0)


@pytest.mark.parametrize("seed", range(ROCK_SPACING_SEEDS))
def test_room_is_the_same_as_against_every_placed_rock(seed: int) -> None:
    generator = random.Random(seed)
    spacing = RockSpacing(ROCK_SPACING_LARGEST)
    placed: list[tuple[float, float, float]] = []
    answers = set()
    for _ in range(ROCK_SPACING_POINTS):
        x, y = (generator.uniform(-ROCK_SPACING_HALF_WIDTH, ROCK_SPACING_HALF_WIDTH) for _ in range(2))
        size = generator.uniform(0.001, ROCK_SPACING_LARGEST)
        expected = all(math.dist((x, y), other[:2]) >= (size + other[2]) / 2.0 for other in placed)
        answers.add(expected)

        assert expected == spacing.allows(np.array([x, y]), size)

        if expected:
            spacing.add(np.array([x, y]), size)
            placed.append((x, y, size))
    assert answers == {True, False}
