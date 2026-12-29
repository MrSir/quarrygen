import copy
import dataclasses
import itertools
import math
from collections.abc import Sequence
from typing import Any

import numpy as np

from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.layout.quarry_layout import (
    FootRubble,
    HeapPiles,
    RockPiece,
    RockRange,
    Rocks,
    SpoilHeap,
    ToePiles,
)
from quarrygen.services.rocks.rock_piles import RockPlacement
from tests.constants.rocks import (
    ROCK_DATA,
    ROCK_FOOT_RUBBLE,
    ROCK_HEAP,
    ROCK_LINE_HEIGHT,
    ROCK_LINE_LENGTH,
    ROCK_LINE_Y,
    ROCK_TOLERANCE,
)


def rock_data(**overrides: Any) -> dict[str, Any]:
    return {**ROCK_DATA, **overrides}


def rock_data_with(keys: tuple[str | int, ...], value: Any) -> dict[str, Any]:
    data = copy.deepcopy(ROCK_DATA)
    target: Any = data
    for key in keys[:-1]:
        target = target[key]
    target[keys[-1]] = value
    return data


def rocks(**overrides: Any) -> Rocks:
    toe = ROCK_DATA["toe_piles"]
    heaps = ROCK_DATA["heap_piles"]
    value = Rocks(
        ROCK_DATA["seed"],
        tuple(RockPiece(**piece) for piece in ROCK_DATA["pieces"]),
        ROCK_DATA["clearance"],
        ROCK_DATA["area_clearance"],
        ROCK_DATA["sink"],
        ROCK_DATA["scale_jitter"],
        ROCK_DATA["tilt_degrees"],
        ToePiles(
            tuple(toe["pieces"]),
            toe["spacing"],
            RockRange(toe["rocks_per_pile"]["min"], toe["rocks_per_pile"]["max"]),
            toe["length"],
            toe["standoff"],
            toe["depth"],
        ),
        HeapPiles(
            tuple(heaps["heaps"]),
            heaps["piles"],
            RockRange(heaps["rocks_per_pile"]["min"], heaps["rocks_per_pile"]["max"]),
            heaps["radius"],
        ),
        ROCK_DATA["floor_rocks"],
    )
    return dataclasses.replace(value, **overrides)


def foot_rubble(**overrides: Any) -> FootRubble:
    values = {**ROCK_FOOT_RUBBLE, **overrides}
    return FootRubble(**{**values, "pieces": tuple(values["pieces"])})


def shrunk(value: Rocks, share: float) -> Rocks:
    return dataclasses.replace(
        value, pieces=tuple(dataclasses.replace(piece, size=piece.size * share) for piece in value.pieces)
    )


def assert_rocks_keep_apart(placed: Sequence[RockPlacement], value: Rocks) -> None:
    sizes = {piece.name: piece.size for piece in value.pieces}
    assert len(placed) > 1
    for one, other in itertools.combinations(placed, 2):
        least = (sizes[one.piece] * one.scale + sizes[other.piece] * other.scale) / 2.0
        assert math.hypot(one.x - other.x, one.y - other.y) >= least - ROCK_TOLERANCE


def spoil_heap() -> SpoilHeap:
    return SpoilHeap(**ROCK_HEAP)


def straight_face() -> FaceLine:
    xs = np.array([0.0, ROCK_LINE_LENGTH])
    toe = np.stack([xs, np.full(2, ROCK_LINE_Y)], axis=1)
    inward = np.tile([0.0, 1.0], (2, 1))
    lip = toe - inward
    heights = np.full(2, ROCK_LINE_HEIGHT)
    return FaceLine(toe, lip, inward, heights, heights)
