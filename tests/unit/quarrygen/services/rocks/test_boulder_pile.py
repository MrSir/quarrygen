import numpy as np
import pytest

from quarrygen.services.rocks.boulder_pile import Boulder, BoulderPile
from tests.boulder_support import boulder_piece, flat_pile
from tests.constants.boulders import BOULDER_PILE_MIDDLE, BOULDER_PILE_SHAPE, BOULDER_TOLERANCE, WHEEL_CHECK_SPACING

OVAL = boulder_piece(0.8, 0.4, 0.2)


@pytest.mark.parametrize("extents", [(0.8, 0.4, 0.2), (0.2, 0.8, 0.4), (0.2, 0.4, 0.8)])
def test_of_size_scales_the_longest_extent_to_the_size(extents: tuple[float, float, float]) -> None:
    boulder = Boulder.of_size(boulder_piece(*extents), 0.4, 30.0)

    assert ("Ball", 30.0) == (boulder.piece, boulder.yaw_degrees)
    assert (0.25, 0.4) == pytest.approx((boulder.scale, boulder.size))
    assert [value / 4.0 for value in extents] == pytest.approx(list(boulder.half_extents))
    assert extents[2] / 2.0 == pytest.approx(boulder.height)


@pytest.mark.parametrize(("yaw", "rows", "columns"), [(0.0, 7, 15), (90.0, 15, 7), (180.0, 7, 15)])
def test_a_footprint_runs_its_length_along_the_yaw(yaw: float, rows: int, columns: int) -> None:
    rises = flat_pile().footprint(Boulder.of_size(OVAL, 0.4, yaw), BOULDER_PILE_MIDDLE).rises

    inside = np.argwhere(np.isfinite(rises))
    assert (rows, columns) == tuple((np.ptp(inside, axis=0) + 1).tolist())
    assert 0.05 == pytest.approx(float(np.max(rises)))


def test_a_boulder_rests_its_height_above_flat_ground() -> None:
    subject = flat_pile(-0.3)

    footprint = subject.footprint(Boulder.of_size(OVAL, 0.4, 15.0), BOULDER_PILE_MIDDLE)

    assert -0.25 == pytest.approx(footprint.rest(subject.dirt))


def test_add_raises_the_rocks_to_the_top_of_the_boulder_and_never_lowers_them() -> None:
    subject = flat_pile()
    footprint = subject.footprint(Boulder.of_size(OVAL, 0.4, 0.0), BOULDER_PILE_MIDDLE)

    subject.add(footprint, 0.1)
    subject.add(footprint, 0.02)

    assert 0.15 == pytest.approx(float(subject.rocks.flat[BOULDER_PILE_MIDDLE]))


@pytest.mark.parametrize("node", [0, 60, 40 * 61, 41 * 61 - 1])
def test_a_boulder_in_a_corner_stays_on_the_grid(node: int) -> None:
    subject = flat_pile()

    subject.add(subject.footprint(Boulder.of_size(OVAL, 0.4, 45.0), node), 0.1)

    assert subject.covers(node)
    assert 0.0 < subject.coverage() < 0.05


def test_coverage_counts_only_dirt_inside_the_area() -> None:
    inside = np.zeros(BOULDER_PILE_SHAPE, dtype=np.bool_)
    inside[:, :30] = True
    subject = BoulderPile(np.zeros(BOULDER_PILE_SHAPE), inside, WHEEL_CHECK_SPACING)
    ball = Boulder.of_size(boulder_piece(1.0, 1.0, 1.0), 0.4, 0.0)

    subject.add(subject.footprint(ball, BOULDER_PILE_MIDDLE + 20), 0.1)
    assert 0.0 == subject.coverage()

    subject.add(subject.footprint(ball, BOULDER_PILE_MIDDLE - 1), 0.1)
    subject.add(subject.footprint(ball, BOULDER_PILE_MIDDLE - 5), 0.1)
    covered = (subject.rocks > 0.0) & inside
    assert float(np.mean(covered[inside])) == pytest.approx(subject.coverage())
    np.testing.assert_array_equal(inside & ~covered, subject.bare())


def test_a_sunken_boulder_covers_nothing() -> None:
    subject = flat_pile()

    subject.add(subject.footprint(Boulder.of_size(OVAL, 0.4, 0.0), BOULDER_PILE_MIDDLE), -0.05 - BOULDER_TOLERANCE)

    assert (False, 0.0, 1.0) == (
        subject.covers(BOULDER_PILE_MIDDLE),
        subject.coverage(),
        subject.openness(BOULDER_PILE_MIDDLE, 0.4),
    )


def test_openness_is_the_bare_share_round_the_place() -> None:
    subject = flat_pile()
    subject.rocks[:, 30:] = 1.0

    assert 4 / 9 == pytest.approx(subject.openness(BOULDER_PILE_MIDDLE, 0.2))


@pytest.mark.parametrize(("step", "count"), [(0.0, 41 * 61), (0.025, 41 * 61), (0.05, 21 * 31), (0.1, 11 * 16)])
def test_bare_every_step_thins_the_bare_places(step: float, count: int) -> None:
    assert count == np.count_nonzero(flat_pile().bare_every(step))
