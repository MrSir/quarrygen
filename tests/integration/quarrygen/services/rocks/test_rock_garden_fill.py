import dataclasses
import time
from typing import Any

import numpy as np
import pytest

from quarrygen.services.layout.quarry_layout import BoulderFill
from quarrygen.services.rocks.rock_piles import RockPlacement
from tests.boulder_support import (
    Ditch,
    PlacedBoulders,
    boulder_fill,
    boulder_garden,
    covered_share,
    dug_ditch,
    fine_wheel_gaps,
    random_wheel_points,
    small_garden,
    wheel_gaps,
)
from tests.constants.boulders import (
    BOULDER_CLASS_LIMITS,
    BOULDER_CLASS_SHARE,
    BOULDER_COVERED_POINTS,
    BOULDER_COVERED_SHARE,
    BOULDER_COVERED_TOLERANCE,
    BOULDER_DITCH_MAX_COUNT,
    BOULDER_DITCH_MAX_SECONDS,
    BOULDER_DITCH_SEEDS,
    BOULDER_EXTREMES,
    BOULDER_GAME_ANGLE,
    BOULDER_GAME_PIECES,
    BOULDER_GARDEN_EXTREMES,
    BOULDER_SMALL_SEEDS,
    BOULDER_TOLERANCE,
    WHEEL_CHECK_EVERYWHERE,
    WHEEL_CHECK_FINE_POINTS,
    WHEEL_CHECK_FINE_SEED,
    WHEEL_CHECK_PROBED,
)


@dataclasses.dataclass(frozen=True, eq=False)
class FilledDitch:
    ditch: Ditch
    fill: BoulderFill
    placed: tuple[RockPlacement, ...]
    seconds: float

    def boulders(self) -> PlacedBoulders:
        return PlacedBoulders(self.placed, self.fill)


def filled(ditch: Ditch, fill: BoulderFill) -> FilledDitch:
    start = time.perf_counter()
    placed = ditch.place(fill)
    return FilledDitch(ditch, fill, placed, time.perf_counter() - start)


def assert_boulders_keep_their_ranges(subject: FilledDitch) -> None:
    boulders = subject.boulders()
    tops = boulders.tops - subject.ditch.level
    assert 0 < len(subject.placed) <= subject.fill.max_count
    assert {(0.0, 0.0)} == {(rock.pitch_degrees, rock.roll_degrees) for rock in subject.placed}
    assert np.isfinite([dataclasses.astuple(rock)[1:] for rock in subject.placed]).all()
    assert subject.fill.size[0] - BOULDER_TOLERANCE <= float(np.min(boulders.sizes))
    assert float(np.max(boulders.sizes)) <= subject.fill.size[1] + BOULDER_TOLERANCE
    assert subject.fill.top[0] - BOULDER_TOLERANCE <= float(np.min(tops))
    assert float(np.max(tops)) <= subject.fill.top[1] + BOULDER_TOLERANCE
    assert float(np.min(subject.ditch.insets(boulders.points))) > 0.0


@pytest.fixture(scope="module", params=BOULDER_DITCH_SEEDS)
def game_ditch(request: pytest.FixtureRequest) -> FilledDitch:
    ditch = dug_ditch(boulder_garden(angle_degrees=BOULDER_GAME_ANGLE))
    return filled(ditch, boulder_fill(seed=request.param, pieces=BOULDER_GAME_PIECES))


@pytest.fixture(scope="module")
def small_ditch() -> Ditch:
    return dug_ditch(small_garden())


def test_every_boulder_keeps_its_size_top_and_place(game_ditch: FilledDitch) -> None:
    assert_boulders_keep_their_ranges(game_ditch)


def test_a_wheel_finds_no_gap(game_ditch: FilledDitch) -> None:
    assert 0 == wheel_gaps(game_ditch.ditch, game_ditch.boulders(), WHEEL_CHECK_EVERYWHERE)


def test_a_wheel_between_the_grid_points_finds_no_gap(game_ditch: FilledDitch) -> None:
    points = random_wheel_points(game_ditch.ditch, WHEEL_CHECK_FINE_POINTS, WHEEL_CHECK_FINE_SEED)

    assert [] == fine_wheel_gaps(game_ditch.ditch, game_ditch.boulders(), points)


def test_each_size_class_has_its_share(game_ditch: FilledDitch) -> None:
    classes = np.digitize(game_ditch.boulders().sizes, BOULDER_CLASS_LIMITS)
    shares = np.bincount(classes, minlength=3) / len(classes)

    assert float(np.min(shares)) >= BOULDER_CLASS_SHARE


def test_the_game_ditch_stays_inside_its_count_and_time(game_ditch: FilledDitch) -> None:
    assert len(game_ditch.placed) <= BOULDER_DITCH_MAX_COUNT
    assert game_ditch.seconds <= BOULDER_DITCH_MAX_SECONDS


def test_the_boulders_cover_the_ditch(game_ditch: FilledDitch) -> None:
    share = covered_share(game_ditch.ditch, game_ditch.boulders(), BOULDER_COVERED_POINTS, WHEEL_CHECK_FINE_SEED)

    assert share >= BOULDER_COVERED_SHARE - BOULDER_COVERED_TOLERANCE


def test_an_empty_ditch_is_one_large_gap_for_the_checks(small_ditch: Ditch) -> None:
    fill = boulder_fill()
    lone = PlacedBoulders(small_ditch.place(fill)[:1], fill)
    points = random_wheel_points(small_ditch, WHEEL_CHECK_FINE_POINTS, WHEEL_CHECK_FINE_SEED)

    assert wheel_gaps(small_ditch, lone, WHEEL_CHECK_PROBED) > 0
    assert len(fine_wheel_gaps(small_ditch, lone, points)) > 0


def test_one_seed_gives_the_same_boulders() -> None:
    first = dug_ditch(boulder_garden()).place(boulder_fill())

    assert first == dug_ditch(boulder_garden()).place(boulder_fill())


def test_another_seed_gives_other_boulders(small_ditch: Ditch) -> None:
    assert small_ditch.place(boulder_fill(seed=1)) != small_ditch.place(boulder_fill(seed=2))


@pytest.mark.parametrize("seed", range(BOULDER_SMALL_SEEDS))
@pytest.mark.parametrize("overrides", [{}, {"size": [0.1, 2.0]}, {"overlap": 0.0}])
def test_a_small_ditch_holds_every_property(overrides: dict[str, Any], seed: int, small_ditch: Ditch) -> None:
    subject = filled(small_ditch, boulder_fill(seed=seed, **overrides))

    assert_boulders_keep_their_ranges(subject)
    assert 0 == wheel_gaps(small_ditch, subject.boulders(), WHEEL_CHECK_PROBED)


@pytest.mark.parametrize("overrides", BOULDER_EXTREMES, ids=str)
def test_every_extreme_of_the_boulders_holds_every_property(overrides: dict[str, Any], small_ditch: Ditch) -> None:
    subject = filled(small_ditch, boulder_fill(**overrides))

    assert_boulders_keep_their_ranges(subject)
    assert 0 == wheel_gaps(small_ditch, subject.boulders(), WHEEL_CHECK_PROBED)


@pytest.mark.parametrize("overrides", BOULDER_GARDEN_EXTREMES, ids=str)
def test_every_extreme_of_the_ditch_holds_every_property(overrides: dict[str, Any]) -> None:
    ditch = dug_ditch(small_garden(**overrides))
    subject = filled(ditch, boulder_fill())

    assert_boulders_keep_their_ranges(subject)
    assert 0 == wheel_gaps(ditch, subject.boulders(), WHEEL_CHECK_PROBED)


@pytest.mark.parametrize(
    ("overrides", "count"),
    [({"max_count": 1}, r"1"), ({"max_count": 50}, r"50"), ({"top": [-0.5, -0.4]}, r"\d+")],
)
def test_a_gap_that_stays_open_is_an_error_with_the_gap_count(
    overrides: dict[str, Any], count: str, small_ditch: Ditch
) -> None:
    message = rf"^layout\.features\.rock_garden\.boulders: {count} boulders leave [1-9]\d* gaps where a wheel reaches"

    with pytest.raises(ValueError, match=message):
        small_ditch.place(boulder_fill(**overrides))
