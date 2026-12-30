import math
import random

import pytest

from quarrygen.services.rocks.boulder_pile import Boulder, BoulderPile, Footprint
from quarrygen.services.rocks.rock_garden_fill import BoulderSettler
from tests.boulder_support import boulder_fill, boulder_piece, flat_pile
from tests.constants.boulders import (
    BOULDER_PILE_MIDDLE,
    BOULDER_SMALL_SEEDS,
    BOULDER_TOLERANCE,
    WHEEL_CHECK_SPACING,
)

BALL = Boulder.of_size(boulder_piece(1.0, 1.0, 1.0), 0.4, 0.0)
DRAWS = range(BOULDER_SMALL_SEEDS)


def pile_with_a_ball(level: float, centre: float) -> BoulderPile:
    subject = flat_pile(level)
    subject.add(subject.footprint(BALL, BOULDER_PILE_MIDDLE), centre)
    return subject


def beside(subject: BoulderPile, steps: int) -> Footprint:
    return subject.footprint(BALL, BOULDER_PILE_MIDDLE + steps)


@pytest.mark.parametrize("draw", DRAWS)
def test_on_dirt_a_boulder_rests_on_the_ground_when_its_top_fits(draw: int) -> None:
    subject = flat_pile(-0.3)
    settler = BoulderSettler(boulder_fill(top=[-0.1, 0.2]), subject)

    assert -0.1 == pytest.approx(settler.on_dirt(BALL, beside(subject, 0), -1.0, random.Random(draw)))


@pytest.mark.parametrize("draw", DRAWS)
@pytest.mark.parametrize("level", [-3.0, -0.6, 0.0, 0.9])
def test_a_top_outside_the_range_is_moved_into_it(level: float, draw: int) -> None:
    subject = flat_pile(level)
    settler = BoulderSettler(boulder_fill(top=[-0.1, 0.2]), subject)

    centre = settler.on_dirt(BALL, beside(subject, 0), -9.0, random.Random(draw))

    assert centre is not None
    assert -0.1 - BOULDER_TOLERANCE <= centre + 0.2 <= 0.2 + BOULDER_TOLERANCE


@pytest.mark.parametrize("draw", DRAWS)
def test_the_top_never_stays_below_the_lowest_asked(draw: int) -> None:
    subject = flat_pile(-3.0)
    settler = BoulderSettler(boulder_fill(top=[-0.1, 0.2]), subject)

    centre = settler.on_dirt(BALL, beside(subject, 0), 0.1, random.Random(draw))

    assert centre is not None
    assert centre + 0.2 >= 0.1 - BOULDER_TOLERANCE


@pytest.mark.parametrize("lowest", [0.2, 0.5])
def test_a_place_that_needs_a_higher_top_than_allowed_is_refused(lowest: float) -> None:
    subject = flat_pile(-0.3)
    settler = BoulderSettler(boulder_fill(top=[-0.1, 0.2]), subject)

    assert settler.on_dirt(BALL, beside(subject, 0), lowest, random.Random(1)) is None
    assert settler.on_pile(BALL, beside(subject, 0), lowest, random.Random(1)) is None


@pytest.mark.parametrize("steps", [0, 4, 8, 12, 15])
@pytest.mark.parametrize("overlap", [0.0, 0.25, 0.5])
def test_on_pile_a_free_boulder_sinks_by_no_more_than_the_overlap(overlap: float, steps: int) -> None:
    subject = pile_with_a_ball(-2.0, -0.3)
    settler = BoulderSettler(boulder_fill(top=[-0.5, 1.0], overlap=overlap), subject)
    footprint = beside(subject, steps)

    centres = [settler.on_pile(BALL, footprint, -9.0, random.Random(draw)) for draw in DRAWS]

    for centre in centres:
        assert centre is not None
        distance = math.hypot(steps * WHEEL_CHECK_SPACING, centre + 0.3)
        assert 1.0 - distance / BALL.size <= overlap + WHEEL_CHECK_SPACING / BALL.size


@pytest.mark.parametrize("overlap", [0.0, 0.25, 0.5])
@pytest.mark.parametrize("steps", [4, 7, 9, 11, 13])
def test_on_pile_equal_boulders_side_by_side_overlap_by_no_more_than_the_overlap(steps: int, overlap: float) -> None:
    subject = pile_with_a_ball(-2.0, 0.0)
    settler = BoulderSettler(boulder_fill(top=[0.199999, 0.2], overlap=overlap), subject)
    share = 1.0 - steps * WHEEL_CHECK_SPACING / BALL.size

    centre = settler.on_pile(BALL, beside(subject, steps), -9.0, random.Random(1))

    assert (centre is None) == (share > overlap)
