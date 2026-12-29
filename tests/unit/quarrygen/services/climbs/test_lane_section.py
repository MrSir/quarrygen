import math
import random

import numpy as np
import pytest

from quarrygen.services.climbs.lane_section import LaneSection, curve_tangent
from tests.constants.climbs import (
    CURVE_CASE_SEEDS,
    CURVE_HEIGHT_TOLERANCE,
    CURVE_SAMPLES,
    CURVE_SLOPE_TOLERANCE,
)

EXTREMES = [
    (15.0, 0.7, 30.0, 11.0),
    (25.5, 0.7, 30.0, 11.0),
    (15.0, 0.65, 30.0, 11.0),
    (16.85, 0.78, 10.0, 6.0),
    (15.0, 0.7, 0.0, 0.0),
    (15.0, 0.7, 30.0, 0.0),
    (15.0, 0.7, 0.0, 11.0),
    (0.001, 0.5, 0.0, 0.0),
    (1000.0, 0.999, 1000.0, 1000.0),
    (1000.0, 0.02, 30.0, 11.0),
]


def slope(rise: float, grade: float, foot_radius: float, crest_radius: float) -> LaneSection:
    return LaneSection(-20.0, 0.0, rise / grade, rise + 2.0, 2.0, grade, foot_radius, crest_radius, "test")


def random_case(seed: int) -> tuple[float, float, float, float]:
    source = random.Random(seed)
    grade = source.uniform(0.05, 0.99)
    rise = source.uniform(1.0, 60.0)
    room = rise / math.sin(math.atan(grade)) / (2.0 * math.tan(math.atan(grade) / 2.0))
    return rise, grade, source.uniform(0.0, 0.95) * room, source.uniform(0.0, 0.95) * room


CASES = EXTREMES + [random_case(seed) for seed in range(CURVE_CASE_SEEDS)]


@pytest.mark.parametrize(("radius", "grade"), [(30.0, 0.7), (11.0, 0.65), (0.0, 0.5), (1000.0, 0.01)])
def test_curve_tangent_is_the_radius_times_the_tangent_of_half_the_angle(radius: float, grade: float) -> None:
    assert radius * (math.sqrt(1.0 + grade**2) - 1.0) / grade == pytest.approx(curve_tangent(radius, grade))


@pytest.mark.parametrize("case", CASES)
def test_heights_fall_from_the_top_to_the_bottom_never_steeper_than_the_grade(
    case: tuple[float, float, float, float],
) -> None:
    rise, grade, _, _ = case
    section = slope(*case)
    stations = np.linspace(section.crest_start() - 5.0, section.foot_end() + 5.0, CURVE_SAMPLES)
    slack = CURVE_HEIGHT_TOLERANCE * max(rise, 1.0)

    heights = section.heights(stations)
    steps = np.diff(heights)

    assert (rise + 2.0, 2.0) == pytest.approx((heights[0], heights[-1]))
    assert bool(np.all(np.isfinite(heights))) is True
    assert float(np.max(steps)) <= slack
    assert float(np.min(steps)) >= -grade * (stations[1] - stations[0]) * (1.0 + CURVE_SLOPE_TOLERANCE) - slack


@pytest.mark.parametrize("case", CASES)
def test_heights_lie_on_a_circle_of_the_given_radius_at_the_crest_and_the_foot(
    case: tuple[float, float, float, float],
) -> None:
    _, _, foot_radius, crest_radius = case
    section = slope(*case)
    crest = np.linspace(section.crest_start(), section.crest_end(), 21)
    foot = np.linspace(section.foot_start(), section.foot_end(), 21)

    crest_distances = np.hypot(
        crest - section.crest_start(), section.heights(crest) - section.top_height + crest_radius
    )
    foot_distances = np.hypot(foot - section.foot_end(), section.heights(foot) - section.bottom_height - foot_radius)

    np.testing.assert_allclose(crest_radius, crest_distances, rtol=1e-9, atol=1e-6)
    np.testing.assert_allclose(foot_radius, foot_distances, rtol=1e-9, atol=1e-6)


@pytest.mark.parametrize("case", CASES)
def test_heights_have_no_step_and_no_kink_where_the_arcs_meet_the_straight(
    case: tuple[float, float, float, float],
) -> None:
    rise, grade, foot_radius, crest_radius = case
    section = slope(*case)
    joins = [
        join
        for join, radius in ((section.crest_end(), crest_radius), (section.foot_start(), foot_radius))
        if radius > 0.1
    ]
    step = 1e-5

    for join in joins:
        before, at, after = section.heights(np.array([join - step, join, join + step]))
        assert grade == pytest.approx((before - at) / step, abs=CURVE_SLOPE_TOLERANCE)
        assert grade == pytest.approx((at - after) / step, abs=CURVE_SLOPE_TOLERANCE)
    assert rise == pytest.approx(section.top_height - section.bottom_height)


@pytest.mark.parametrize(
    "case",
    [
        (1.0, 0.7, 30.0, 11.0),
        (15.0, 0.7, 100.0, 11.0),
        (15.0, 0.7, 30.0, 100.0),
        (0.0, 0.7, 0.0, 1.0),
        (-5.0, 0.7, 0.0, 0.0),
        (math.nan, 0.7, 0.0, 0.0),
        (math.inf, 0.7, 0.0, 0.0),
        (15.0, 0.7, math.nan, 0.0),
        (15.0, 0.7, 0.0, math.nan),
        (15.0, 0.7, math.inf, 0.0),
        (15.0, 0.7, 0.0, math.inf),
    ],
)
def test_a_slope_too_short_for_its_arcs_or_not_finite_is_refused_by_name(
    case: tuple[float, float, float, float],
) -> None:
    with pytest.raises(ValueError, match="^test: a slope of"):
        slope(*case)


def test_on_curve_covers_only_the_two_arcs() -> None:
    section = slope(15.0, 0.7, 30.0, 11.0)
    middle = (section.crest_end() + section.foot_start()) / 2.0
    crest = (section.crest_start() + section.crest_end()) / 2.0
    foot = (section.foot_start() + section.foot_end()) / 2.0
    stations = np.array([section.crest_start() - 1.0, crest, middle, foot, section.foot_end() + 1.0])

    assert [False, True, False, True, False] == section.on_curve(stations).tolist()


def test_a_slope_without_radii_has_no_curve() -> None:
    assert not np.any(slope(15.0, 0.7, 0.0, 0.0).on_curve(np.linspace(-10.0, 40.0, 501)))


def test_outside_and_slope_distances_start_at_the_ends_of_the_arcs() -> None:
    section = slope(15.0, 0.7, 30.0, 11.0)
    stations = np.array([section.crest_start() - 2.0, 5.0, section.foot_end() + 3.0])

    np.testing.assert_allclose([0.0, 0.0, 3.0], section.outside(stations), atol=1e-9)
    np.testing.assert_allclose([2.0, 0.0, 3.0], section.slope_distances(stations), atol=1e-9)


def test_levels_are_the_top_and_the_bottom_height() -> None:
    assert [17.0, 2.0] == slope(15.0, 0.7, 30.0, 11.0).levels().tolist()


def test_spreads_grow_at_the_bank_slope_sideways_and_at_their_own_slopes_past_the_ends() -> None:
    section = slope(15.0, 0.7, 30.0, 11.0)
    middle = (section.crest_end() + section.foot_start()) / 2.0
    stations = np.array([
        section.crest_start(),
        middle,
        section.foot_end(),
        middle,
        section.crest_start() - 2.0,
        section.foot_end() + 2.0,
        section.crest_start() - 2.0,
        section.foot_end() + 2.0,
    ])
    laterals = np.array([0.0, 0.0, 0.0, 4.0, 0.0, 0.0, 4.0, 4.0])

    spreads = section.spreads(stations, laterals, 0.5, 3.0, 5.0)

    np.testing.assert_allclose(
        [0.0, 0.0, 0.0, 2.0, 6.0, 10.0, math.hypot(2.0, 6.0), math.hypot(2.0, 10.0)], spreads, atol=1e-9
    )
