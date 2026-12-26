import math
import random
from collections.abc import Callable

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import RockPiece, Rocks
from quarrygen.services.rocks.rock_ground import KeepOut, RockGround
from quarrygen.services.rocks.rock_piles import RockDropper, RockPiles, RockPlacement
from tests.constants.rocks import (
    ROCK_FLOOR_HIGH,
    ROCK_FLOOR_LOW,
    ROCK_FLOOR_SPLIT_X,
    ROCK_GRID_SHAPE,
    ROCK_GRID_SPACING,
    ROCK_GROUND_HEIGHT,
    ROCK_LINE_Y,
    ROCK_TOLERANCE,
)
from tests.constants.selection import PICK_COUNT, PICK_WEIGHT_MAGNITUDES, PICK_WEIGHT_SETS
from tests.rock_support import rocks, spoil_heap, straight_face
from tests.selection_support import assert_shares


def ground(mask: np.ndarray | None = None) -> RockGround:
    keep_outs = () if mask is None else (KeepOut(mask, 0.0, 5.0, ROCK_GRID_SPACING),)
    return RockGround(np.full(ROCK_GRID_SHAPE, ROCK_GROUND_HEIGHT), keep_outs, ROCK_GRID_SPACING)


def piles(value: Rocks, mask: np.ndarray | None = None) -> RockPiles:
    return RockPiles(value, RockDropper(value, ground(mask)))


def everywhere(_: FloatArray) -> bool:
    return True


def floor(
    value: Rocks, mask: np.ndarray | None = None, on_floor: Callable[[FloatArray], bool] = everywhere
) -> tuple[RockPlacement, ...]:
    return tuple(piles(value, mask).floor(np.array(ROCK_FLOOR_LOW), np.array(ROCK_FLOOR_HIGH), on_floor))


def test_drop_sinks_the_rock_by_its_share_of_the_scaled_size() -> None:
    value = rocks()
    piece = value.pieces[2]

    placement = RockDropper(value, ground()).drop(piece, np.array([30.0, 40.0]), random.Random(3))

    assert placement is not None
    assert (piece.name, 30.0, 40.0) == (placement.piece, placement.x, placement.y)
    assert pytest.approx(ROCK_GROUND_HEIGHT - value.sink * piece.size * placement.scale) == placement.z
    assert 1.0 - value.scale_jitter <= placement.scale <= 1.0 + value.scale_jitter
    assert 0.0 <= placement.yaw_degrees <= 360.0
    assert max(abs(placement.pitch_degrees), abs(placement.roll_degrees)) <= value.tilt_degrees


def test_drop_gives_nothing_on_a_keep_out() -> None:
    value = rocks()
    mask = np.ones(ROCK_GRID_SHAPE, dtype=np.bool_)

    assert RockDropper(value, ground(mask)).drop(value.pieces[0], np.array([30.0, 40.0]), random.Random(3)) is None


def test_the_same_seed_places_the_same_rocks() -> None:
    value = rocks()

    assert floor(value) == floor(value)
    assert tuple(piles(value).toe((straight_face(),))) == tuple(piles(value).toe((straight_face(),)))


def test_another_seed_places_other_rocks() -> None:
    assert floor(rocks(seed=1)) != floor(rocks(seed=2))


def test_floor_places_the_asked_count_inside_the_bounds() -> None:
    value = rocks()

    result = floor(value)

    assert value.floor_rocks == len(result)
    assert all(ROCK_FLOOR_LOW[0] <= rock.x <= ROCK_FLOOR_HIGH[0] for rock in result)
    assert all(ROCK_FLOOR_LOW[1] <= rock.y <= ROCK_FLOOR_HIGH[1] for rock in result)


def test_floor_places_rocks_only_on_the_floor() -> None:
    result = floor(rocks(), on_floor=lambda point: point[0] < ROCK_FLOOR_SPLIT_X)

    assert result
    assert all(rock.x < ROCK_FLOOR_SPLIT_X for rock in result)


def test_floor_gives_up_when_nowhere_is_allowed() -> None:
    assert () == floor(rocks(), np.ones(ROCK_GRID_SHAPE, dtype=np.bool_))


def test_toe_puts_the_listed_pieces_out_from_the_face_within_the_pile_band() -> None:
    value = rocks()
    toe = value.toe_piles

    result = tuple(piles(value).toe((straight_face(),)))

    sizes = {piece.name: piece.size for piece in value.pieces}
    assert result
    assert {rock.piece for rock in result} <= set(toe.pieces)
    for rock in result:
        out = rock.y - ROCK_LINE_Y
        nearest = toe.standoff + sizes[rock.piece] / 2.0
        assert nearest - ROCK_TOLERANCE <= out <= nearest + toe.depth + ROCK_TOLERANCE


def test_toe_makes_one_pile_per_spacing_of_face() -> None:
    value = rocks()
    count = math.floor(straight_face().length() / value.toe_piles.spacing)

    result = tuple(piles(value).toe((straight_face(),)))

    assert count * value.toe_piles.rocks.lowest <= len(result) <= count * value.toe_piles.rocks.highest


def test_heaps_put_the_rocks_round_the_foot_of_the_heap() -> None:
    value = rocks()
    heap = spoil_heap()
    foot = heap.top_radius + heap.height / heap.slope

    result = tuple(piles(value).heaps((heap,)))

    count = value.heap_piles.piles
    assert count * value.heap_piles.rocks.lowest <= len(result) <= count * value.heap_piles.rocks.highest
    for rock in result:
        distance = math.hypot(rock.x - heap.centre[0], rock.y - heap.centre[1])
        assert (
            foot - value.heap_piles.radius - ROCK_TOLERANCE
            <= distance
            <= foot + value.heap_piles.radius + ROCK_TOLERANCE
        )


def test_no_heaps_place_nothing() -> None:
    assert () == tuple(piles(rocks()).heaps(()))


def rock_pieces(weights: tuple[float, ...]) -> tuple[RockPiece, ...]:
    return tuple(RockPiece(str(index), 1.0, weight) for index, weight in enumerate(weights))


def dropper_picks(dropper: RockDropper, pieces: tuple[RockPiece, ...] | None = None) -> list[str]:
    generator = random.Random(1)
    return [dropper.pick(generator, pieces).name for _ in range(PICK_COUNT)]


@pytest.mark.parametrize("weights", [*PICK_WEIGHT_SETS, *((value, value) for value in PICK_WEIGHT_MAGNITUDES)])
def test_pick_gives_each_of_the_layout_pieces_its_share(weights: tuple[float, ...]) -> None:
    value = rocks(pieces=rock_pieces(weights))

    result = dropper_picks(RockDropper(value, ground()))

    assert_shares(result, [piece.name for piece in value.pieces], weights)


@pytest.mark.parametrize("weights", [(5e-324, 5e-324), (2.0, 1.0)])
def test_pick_gives_each_of_the_asked_pieces_its_share(weights: tuple[float, ...]) -> None:
    pieces = rock_pieces(weights)

    result = dropper_picks(RockDropper(rocks(), ground()), pieces)

    assert_shares(result, [piece.name for piece in pieces], weights)
