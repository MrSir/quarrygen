import math
import random
from collections.abc import Callable

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.layout_fields import LayoutFields
from quarrygen.services.layout.quarry_layout import RockPiece, Rocks
from quarrygen.services.layout.rocks_section import RocksReader
from quarrygen.services.rocks.rock_ground import KeepOut, RockGround
from quarrygen.services.rocks.rock_piles import RockDropper, RockPiles, RockPlacement, largest_rock
from tests.constants.rocks import (
    ROCK_CROWDED_FLOOR,
    ROCK_EXTREME_LAYOUTS,
    ROCK_FLOOR_HIGH,
    ROCK_FLOOR_LOW,
    ROCK_FLOOR_SPLIT_X,
    ROCK_GRID_SHAPE,
    ROCK_GRID_SPACING,
    ROCK_GROUND_HEIGHT,
    ROCK_LARGEST_SIZE,
    ROCK_LINE_Y,
    ROCK_NOT_FINITE,
    ROCK_TINY_SIZES,
    ROCK_TOLERANCE,
)
from tests.constants.selection import PICK_COUNT, PICK_WEIGHT_MAGNITUDES, PICK_WEIGHT_SETS
from tests.rock_support import assert_rocks_keep_apart, rock_data_with, rocks, spoil_heap, straight_face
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


def test_largest_rock_is_the_largest_piece_at_its_largest_scale() -> None:
    assert pytest.approx(2.5 * 1.15) == largest_rock(rocks())


def test_drop_gives_nothing_where_a_rock_already_lies() -> None:
    value = rocks()
    dropper = RockDropper(value, ground())

    assert dropper.drop(value.pieces[2], np.array([30.0, 40.0]), random.Random(3)) is not None
    assert dropper.drop(value.pieces[0], np.array([30.5, 40.0]), random.Random(3)) is None
    assert dropper.drop(value.pieces[0], np.array([33.0, 40.0]), random.Random(3)) is not None


def test_a_rock_that_was_left_out_takes_no_room() -> None:
    value = rocks()
    dropper = RockDropper(value, ground())
    generator = random.Random(3)

    assert dropper.drop(value.pieces[2], np.array([30.0, 40.0]), generator) is not None
    assert dropper.drop(value.pieces[2], np.array([31.8, 40.0]), generator) is None
    assert dropper.drop(value.pieces[0], np.array([31.8, 40.0]), generator) is not None


def test_drop_largest_first_gives_the_room_to_the_largest_rock() -> None:
    value = rocks()
    point = np.array([30.0, 40.0])

    placed = RockDropper(value, ground()).drop_largest_first(
        [(piece, point) for piece in value.pieces], random.Random(3)
    )

    assert [rock.piece for rock in placed] == ["Large"]


def test_drop_largest_first_keeps_the_order_of_rocks_of_one_size() -> None:
    value = rocks()
    small, medium, large = value.pieces
    asked = [(small, 10.0), (large, 20.0), (medium, 30.0), (large, 40.0), (small, 50.0)]

    placed = RockDropper(value, ground()).drop_largest_first(
        [(piece, np.array([x, 40.0])) for piece, x in asked], random.Random(3)
    )

    assert [rock.x for rock in placed] == [20.0, 40.0, 30.0, 10.0, 50.0]


def test_drop_largest_first_of_nothing_is_nothing() -> None:
    assert [] == list(RockDropper(rocks(), ground()).drop_largest_first([], random.Random(3)))


@pytest.mark.parametrize("seed", range(20))
def test_rocks_of_all_piles_of_one_dropper_keep_apart(seed: int) -> None:
    value = rocks(seed=seed)
    subject = piles(value)
    low, high = np.array(ROCK_FLOOR_LOW), np.array(ROCK_FLOOR_HIGH)

    placed = (*subject.toe((straight_face(),)), *subject.heaps((spoil_heap(),)), *subject.floor(low, high, everywhere))

    assert_rocks_keep_apart(placed, value)


def test_a_crowded_floor_keeps_its_rocks_apart() -> None:
    value = rocks(floor_rocks=ROCK_CROWDED_FLOOR)

    result = floor(value)

    assert len(result) <= ROCK_CROWDED_FLOOR
    assert_rocks_keep_apart(result, value)


@pytest.mark.parametrize("size", ROCK_TINY_SIZES)
def test_floor_places_rocks_of_the_smallest_sizes_the_layout_accepts(size: float) -> None:
    value = rocks(pieces=(RockPiece("Tiny", size, 1.0),))

    assert value.floor_rocks == len(floor(value))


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


@pytest.mark.parametrize("value", ROCK_NOT_FINITE)
@pytest.mark.parametrize("axis", [0, 1])
def test_drop_gives_nothing_at_a_point_that_is_not_finite(axis: int, value: float) -> None:
    layout = rocks()
    point = np.array([30.0, 40.0])
    point[axis] = value
    mask = np.zeros(ROCK_GRID_SHAPE, dtype=np.bool_)

    assert RockDropper(layout, ground(mask)).drop(layout.pieces[0], point, random.Random(3)) is None


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize(("keys", "extreme"), ROCK_EXTREME_LAYOUTS)
def test_every_layout_the_reader_accepts_gives_finite_rocks_that_keep_apart(
    keys: tuple[str | int, ...], extreme: float, seed: int
) -> None:
    value = RocksReader().read(LayoutFields({**rock_data_with(keys, extreme), "seed": seed}, "rocks"))
    subject = piles(value)
    low, high = np.array(ROCK_FLOOR_LOW), np.array(ROCK_FLOOR_HIGH)

    placed = (*subject.toe((straight_face(),)), *subject.heaps((spoil_heap(),)), *subject.floor(low, high, everywhere))

    assert all(math.isfinite(number) for rock in placed for number in (rock.x, rock.y, rock.z, rock.scale))
    assert_rocks_keep_apart(placed, value)


def test_a_rock_of_the_largest_size_has_a_finite_height_and_fills_the_map() -> None:
    piece = RockPiece("Huge", ROCK_LARGEST_SIZE, 1.0)
    value = rocks(pieces=(piece,), sink=1.0)
    dropper = RockDropper(value, ground())

    placement = dropper.drop(piece, np.array([30.0, 40.0]), random.Random(3))

    assert placement is not None
    assert pytest.approx(ROCK_GROUND_HEIGHT - ROCK_LARGEST_SIZE * placement.scale) == placement.z
    assert dropper.drop(piece, np.array([100.0, 100.0]), random.Random(3)) is None
