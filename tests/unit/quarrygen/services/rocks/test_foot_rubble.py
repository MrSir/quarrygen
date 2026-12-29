from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.quarry_layout import Rocks
from quarrygen.services.rocks.foot_rubble import FootRubbleLayer
from quarrygen.services.rocks.rock_ground import KeepOut, RockGround
from quarrygen.services.rocks.rock_piles import RockDropper, RockPlacement
from quarrygen.services.walls.wall_runs import WallRun
from quarrygen.services.walls.wall_surface import WallFoot
from tests.constants.rocks import (
    ROCK_FOOT_REACH,
    ROCK_FOOT_ROOMY_SHARE,
    ROCK_FOOT_RUBBLE,
    ROCK_FOOT_RUNS,
    ROCK_FOOT_SEEDS,
    ROCK_FOOT_SPREAD,
    ROCK_GRID_SHAPE,
    ROCK_GRID_SPACING,
    ROCK_GROUND_HEIGHT,
    ROCK_LINE_Y,
    ROCK_TOLERANCE,
)
from tests.rock_support import assert_rocks_keep_apart, foot_rubble, rocks, shrunk


def straight_foot(_: int, __: WallRun, stations: FloatArray) -> WallFoot:
    points = np.column_stack([stations, np.full(len(stations), ROCK_LINE_Y)])
    return WallFoot(points, np.tile([0.0, 1.0], (len(stations), 1)))


def place(
    mocker: pytest_mock.MockerFixture,
    runs: tuple[tuple[float, float], ...] = ROCK_FOOT_RUNS[:1],
    value: Rocks | None = None,
    mask: BoolArray | None = None,
    **changes: Any,
) -> tuple[RockPlacement, ...]:
    walls = mocker.MagicMock()
    walls.runs.return_value = tuple((face % 2, WallRun(*run)) for face, run in enumerate(runs))
    walls.foot.side_effect = straight_foot
    keep_outs = () if mask is None else (KeepOut(mask, 0.0, 5.0, ROCK_GRID_SPACING),)
    ground = RockGround(np.full(ROCK_GRID_SHAPE, ROCK_GROUND_HEIGHT), keep_outs, ROCK_GRID_SPACING)
    owner = value or rocks()
    return tuple(FootRubbleLayer(owner, foot_rubble(**changes), RockDropper(owner, ground), walls).place())


@pytest.mark.parametrize("run", ROCK_FOOT_RUNS)
@pytest.mark.parametrize("seed", range(ROCK_FOOT_SEEDS))
def test_rocks_lie_along_the_run_and_against_the_foot(
    seed: int, run: tuple[float, float], mocker: pytest_mock.MockerFixture
) -> None:
    value = rocks(seed=seed)
    sizes = {piece.name: piece.size for piece in value.pieces}

    placed = place(mocker, (run,), value)

    assert bool(placed) is True
    for rock in placed:
        out = rock.y - ROCK_LINE_Y - ROCK_FOOT_REACH * sizes[rock.piece]
        assert run[0] <= rock.x <= run[1]
        assert -ROCK_TOLERANCE <= out <= ROCK_FOOT_RUBBLE["depth"] + ROCK_TOLERANCE


def test_only_the_named_pieces_are_used(mocker: pytest_mock.MockerFixture) -> None:
    assert {"Small", "Medium"} == {rock.piece for rock in place(mocker)}
    assert {"Large"} == {rock.piece for rock in place(mocker, pieces=("Large",))}


@pytest.mark.parametrize("coverage", [0.1, 0.6, 0.9])
@pytest.mark.parametrize("seed", range(ROCK_FOOT_SEEDS))
def test_every_stretch_holds_one_covered_part_and_a_clean_rest(
    seed: int, coverage: float, mocker: pytest_mock.MockerFixture
) -> None:
    stretch, density = ROCK_FOOT_RUBBLE["stretch"], ROCK_FOOT_RUBBLE["rocks_per_metre"]
    covered = coverage * stretch

    value = shrunk(rocks(seed=seed), ROCK_FOOT_ROOMY_SHARE)

    xs = np.array([rock.x for rock in place(mocker, value=value, coverage=coverage)])

    for number in range(round(ROCK_FOOT_RUNS[0][1] / stretch)):
        inside = xs[(xs >= number * stretch) & (xs < (number + 1) * stretch)]
        assert np.ptp(inside) <= covered
        least, most = (covered * density * share for share in ROCK_FOOT_SPREAD)
        assert least - 1.0 <= len(inside) <= most + 1.0


@pytest.mark.parametrize("seed", range(ROCK_FOOT_SEEDS))
def test_rubble_keeps_apart_and_only_leaves_out_rocks_without_room(
    seed: int, mocker: pytest_mock.MockerFixture
) -> None:
    value = rocks(seed=seed)

    placed = place(mocker, value=value, coverage=1.0)

    assert_rocks_keep_apart(placed, value)
    assert 0 < len(placed) < len(place(mocker, value=shrunk(value, ROCK_FOOT_ROOMY_SHARE), coverage=1.0))


def test_rubble_places_the_largest_rocks_of_a_run_first(mocker: pytest_mock.MockerFixture) -> None:
    sizes = {piece.name: piece.size for piece in rocks().pieces}

    order = [sizes[rock.piece] for rock in place(mocker)]

    assert len(set(order)) == 2
    assert order == sorted(order, reverse=True)


def test_full_coverage_leaves_no_gap(mocker: pytest_mock.MockerFixture) -> None:
    value = shrunk(rocks(), ROCK_FOOT_ROOMY_SHARE)

    xs = np.array([rock.x for rock in place(mocker, value=value, coverage=1.0)])
    longest = 2.0 / (ROCK_FOOT_RUBBLE["rocks_per_metre"] * ROCK_FOOT_SPREAD[0])

    assert np.max(np.diff(np.sort(xs), prepend=0.0, append=ROCK_FOOT_RUNS[0][1])) <= 1.1 * longest


@pytest.mark.parametrize("changes", [{"coverage": 0.0}, {"rocks_per_metre": 0.0}])
def test_nothing_lies_there_without_coverage_or_density(
    changes: dict[str, Any], mocker: pytest_mock.MockerFixture
) -> None:
    assert () == place(mocker, **changes)


@pytest.mark.parametrize("stretch", [250.0, 1.7e308])
def test_a_stretch_longer_than_the_run_is_one_stretch(stretch: float, mocker: pytest_mock.MockerFixture) -> None:
    run = ROCK_FOOT_RUNS[1]

    xs = [rock.x for rock in place(mocker, (run,), stretch=stretch)]

    assert bool(xs) is True
    assert max(xs) - min(xs) <= ROCK_FOOT_RUBBLE["coverage"] * (run[1] - run[0])


def test_no_depth_puts_every_rock_at_the_foot(mocker: pytest_mock.MockerFixture) -> None:
    ys = {(rock.piece, round(rock.y - ROCK_LINE_Y, 6)) for rock in place(mocker, depth=0.0)}

    assert {("Small", 0.09), ("Medium", 0.3)} == ys


def test_every_run_has_its_own_rocks_whatever_runs_follow(mocker: pytest_mock.MockerFixture) -> None:
    run = ROCK_FOOT_RUNS[1]

    alone, both = place(mocker, (run,)), place(mocker, (run, run))

    assert alone == both[: len(alone)]
    assert alone != both[len(alone) :]


def test_no_runs_give_no_rocks(mocker: pytest_mock.MockerFixture) -> None:
    assert () == place(mocker, ())


def test_rocks_stay_off_the_keep_outs(mocker: pytest_mock.MockerFixture) -> None:
    mask = np.zeros(ROCK_GRID_SHAPE, dtype=np.bool_)
    mask[:, 40:60] = True

    xs = np.array([rock.x for rock in place(mocker, mask=mask)])

    assert bool(np.any(xs < 40.0)) is True
    assert bool(np.any(xs > 60.0)) is True
    assert bool(np.any((xs > 39.0) & (xs < 60.0))) is False


def test_rocks_are_the_same_for_the_same_seed_and_differ_for_another(mocker: pytest_mock.MockerFixture) -> None:
    assert place(mocker) == place(mocker)
    assert place(mocker) != place(mocker, value=rocks(seed=2))
