import math

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.rocks.wheel_probe import WheelProbe
from tests.constants.boulders import (
    BOULDER_TOLERANCE,
    PROBE_GRID_SHAPE,
    PROBE_HOLE_CENTRE,
    PROBE_HOLE_RADIUS,
    PROBE_NARROW_RADIUS,
    PROBE_ROCK_HEIGHT,
    PROBE_SLOT_SIZE,
    WHEEL_CHECK_HEADINGS,
    WHEEL_CHECK_RADIUS,
    WHEEL_CHECK_SPACING,
)

EVERYWHERE = np.ones(PROBE_GRID_SHAPE, dtype=np.bool_)
FLAT = np.zeros(PROBE_GRID_SHAPE)


def from_hole() -> FloatArray:
    rows, columns = (np.arange(count) * WHEEL_CHECK_SPACING for count in PROBE_GRID_SHAPE)
    return np.stack(np.meshgrid(columns, rows), axis=-1) - np.array(PROBE_HOLE_CENTRE)


def rocks_with(hole: BoolArray) -> FloatArray:
    return np.where(hole, -np.inf, PROBE_ROCK_HEIGHT)


def round_hole(radius: float) -> FloatArray:
    return rocks_with(np.linalg.norm(from_hole(), axis=-1) < radius)


def slot(degrees: float) -> FloatArray:
    turn = math.radians(degrees)
    local = from_hole() @ np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
    return rocks_with(np.asarray((np.abs(local) < np.array(PROBE_SLOT_SIZE) / 2.0).all(axis=-1)))


def probe(dirt: FloatArray = FLAT, inside: BoolArray = EVERYWHERE) -> WheelProbe:
    return WheelProbe(dirt, inside, WHEEL_CHECK_SPACING)


def hole_node() -> int:
    column, row = (round(value / WHEEL_CHECK_SPACING) for value in PROBE_HOLE_CENTRE)
    return row * PROBE_GRID_SHAPE[1] + column


def test_a_flat_pile_has_no_gap() -> None:
    subject = probe()

    assert len(subject.nodes) > 0
    assert not subject.gaps(np.full(PROBE_GRID_SHAPE, PROBE_ROCK_HEIGHT)).any()


def test_dirt_without_rocks_is_a_gap_everywhere() -> None:
    assert probe().gaps(np.full(PROBE_GRID_SHAPE, -np.inf)).all()


def test_the_probe_finds_the_one_wide_hole_and_nothing_else() -> None:
    subject = probe()

    found = subject.nodes[subject.gaps(round_hole(PROBE_HOLE_RADIUS))]

    distances = np.linalg.norm(from_hole().reshape(-1, 2)[found], axis=1)
    assert float(np.min(distances)) < WHEEL_CHECK_SPACING * 2.0
    assert float(np.max(distances)) < PROBE_HOLE_RADIUS


def test_a_hole_too_narrow_for_the_wheel_is_no_gap() -> None:
    assert not probe().gaps(round_hole(PROBE_NARROW_RADIUS)).any()


@pytest.mark.parametrize("heading", range(WHEEL_CHECK_HEADINGS))
def test_the_probe_finds_a_slot_along_each_heading(heading: int) -> None:
    subject = probe()

    assert subject.gaps(slot(180.0 * heading / WHEEL_CHECK_HEADINGS)).any()


def test_rock_level_with_the_dirt_is_a_gap() -> None:
    assert probe().gaps(FLAT).all()


def test_only_places_inside_the_area_are_probed() -> None:
    inside = np.zeros(PROBE_GRID_SHAPE, dtype=np.bool_)
    inside[40:60, 30:80] = True

    nodes = probe(inside=inside).nodes

    assert len(nodes) == 10 * 25
    assert inside.ravel()[nodes].all()


def test_gaps_at_agrees_with_all_gaps() -> None:
    subject = probe()
    rocks = round_hole(PROBE_HOLE_RADIUS)
    numbers = np.arange(0, len(subject.nodes), 3)

    np.testing.assert_array_equal(subject.gaps(rocks)[numbers], subject.gaps_at(rocks, numbers))


@pytest.mark.parametrize(("row", "column"), [(60, 60), (0, 0), (120, 120), (20, 100)])
def test_near_holds_every_place_a_new_rock_can_change(row: int, column: int) -> None:
    subject = probe()
    before = subject.gaps(np.full(PROBE_GRID_SHAPE, -np.inf))
    rocks = np.full(PROBE_GRID_SHAPE, -np.inf)
    rocks[row, column] = WHEEL_CHECK_RADIUS * 2.0

    changed = np.flatnonzero(before != subject.gaps(rocks))

    assert set(changed.tolist()) <= set(subject.near(slice(row, row + 1), slice(column, column + 1)).tolist())


def test_the_closing_height_closes_the_gap_at_its_place_and_less_does_not() -> None:
    slope = from_hole()[..., 0] * 0.25
    subject = probe(slope)
    number = int(np.flatnonzero(subject.nodes == hole_node())[0])
    rocks = np.full(PROBE_GRID_SHAPE, -np.inf)
    results = []
    for change in (-BOULDER_TOLERANCE, BOULDER_TOLERANCE):
        rocks.flat[hole_node()] = subject.closing_height(number) + change
        results.append(bool(subject.gaps_at(rocks, np.array([number]))[0]))

    assert [True, False] == results
