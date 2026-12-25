from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.anchors.benchmark_route import BenchmarkRouteBuilder, RoutePath
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import AnchorLeg, BenchmarkRoute, PathLeg
from tests.constants.build import RIM_ROAD_SQUARE, ROUTE_END_STATIONS, ROUTE_UNWRAPPED_STATIONS
from tests.constants.geometry import BENT_PATH

SQUARE_LENGTH = 400.0


def ring(counterclockwise: bool = True) -> RoutePath:
    points = np.asarray(RIM_ROAD_SQUARE)
    return RoutePath(points if counterclockwise else points[::-1].copy(), True)


def bent() -> RoutePath:
    return RoutePath(np.asarray(BENT_PATH), False)


def route_builder(mocker: pytest_mock.MockerFixture) -> tuple[BenchmarkRouteBuilder, Any]:
    placer = mocker.MagicMock()
    anchors = (Anchor("pad", 50.0, 50.0, 2.0, 0.0), Anchor("gate", 60.0, 40.0, 2.0, 0.0))
    return BenchmarkRouteBuilder({"ring": ring(), "bent": bent()}, anchors, placer), placer


def test_route_path_length_is_the_polyline_length() -> None:
    assert (SQUARE_LENGTH, 7.0) == (ring().length(), bent().length())


@pytest.mark.parametrize(("point", "expected"), [((50.0, -5.0), 50.0), ((105.0, 30.0), 130.0), ((-2.0, 60.0), 340.0)])
def test_route_path_nearest_station_projects_the_point_on_the_path(point: tuple[float, float], expected: float) -> None:
    assert expected == pytest.approx(ring().nearest_station(np.asarray(point)))


@pytest.mark.parametrize(("counterclockwise", "expected"), [(True, True), (False, False)])
def test_route_path_counterclockwise_follows_the_point_order(counterclockwise: bool, expected: bool) -> None:
    assert expected is ring(counterclockwise).counterclockwise()


@pytest.mark.parametrize(
    ("counterclockwise", "clockwise", "expected"),
    [
        (True, None, True),
        (True, True, False),
        (True, False, True),
        (False, True, True),
        (False, False, False),
    ],
)
def test_route_path_forward_goes_with_the_point_order_unless_the_leg_turns_the_other_way(
    counterclockwise: bool, clockwise: bool | None, expected: bool
) -> None:
    assert expected is ring(counterclockwise).forward(PathLeg("ring", None, clockwise))


@pytest.mark.parametrize("clockwise", [None, True, False])
def test_route_path_forward_on_an_open_path_is_always_forward(clockwise: bool | None) -> None:
    assert bent().forward(PathLeg("bent", None, clockwise)) is True


@pytest.mark.parametrize(("clockwise", "start", "expected"), ROUTE_END_STATIONS)
def test_route_path_end_station_without_a_target_goes_once_round_a_closed_path(
    clockwise: bool | None, start: float, expected: float
) -> None:
    assert expected == ring().end_station(start, PathLeg("ring", None, clockwise))


@pytest.mark.parametrize(("start", "expected"), [(0.0, 7.0), (3.5, 7.0), (3.6, 0.0), (7.0, 0.0)])
def test_route_path_end_station_without_a_target_runs_an_open_path_to_its_far_end(
    start: float, expected: float
) -> None:
    assert expected == bent().end_station(start, PathLeg("bent"))


@pytest.mark.parametrize(("clockwise", "start", "target", "expected"), ROUTE_UNWRAPPED_STATIONS)
def test_route_path_end_station_with_a_target_unwraps_the_way_round_a_closed_path(
    clockwise: bool | None, start: float, target: tuple[float, float], expected: float
) -> None:
    assert expected == pytest.approx(ring().end_station(start, PathLeg("ring", target, clockwise)))


def test_route_path_end_station_with_a_target_on_an_open_path_is_the_nearest_station() -> None:
    assert 5.0 == pytest.approx(bent().end_station(6.0, PathLeg("bent", (4.0, 2.0), True)))


def test_route_path_walk_wraps_round_a_closed_path() -> None:
    np.testing.assert_allclose([[0.0, 50.0], [0.0, 0.0], [50.0, 0.0]], ring().walk(350.0, 450.0, 50.0))


def test_route_path_walk_steps_evenly_no_wider_than_the_spacing() -> None:
    result = bent().walk(0.0, 7.0, 3.0)

    np.testing.assert_allclose([[0.0, 0.0], [7.0 / 3.0, 0.0], [3.0, 5.0 / 3.0], [3.0, 4.0]], result)


def test_route_path_walk_backwards() -> None:
    np.testing.assert_allclose([[50.0, 0.0], [0.0, 0.0], [0.0, 50.0]], ring().walk(50.0, -50.0, 50.0))


def test_route_path_walk_of_no_length_keeps_both_ends() -> None:
    np.testing.assert_allclose([[3.0, 1.0], [3.0, 1.0]], bent().walk(4.0, 4.0, 2.0))


def test_builder_distinct_drops_repeated_neighbouring_points() -> None:
    points = np.array([[0.0, 0.0], [0.0, 0.0], [1.0, 0.0], [1.0, 0.0], [0.0, 0.0]])

    np.testing.assert_allclose([[0.0, 0.0], [1.0, 0.0], [0.0, 0.0]], BenchmarkRouteBuilder.distinct(points))


def test_builder_leg_through_anchors_visits_each_named_anchor(mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = route_builder(mocker)

    result = builder.leg(0, AnchorLeg(("gate", "pad")), np.zeros((0, 2)), 10.0)

    np.testing.assert_allclose([[60.0, 40.0], [50.0, 50.0]], result)


def test_builder_first_path_leg_starts_at_the_start_of_the_path(mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = route_builder(mocker)

    result = builder.leg(0, PathLeg("bent"), np.zeros((0, 2)), 4.0)

    np.testing.assert_allclose([[0.0, 0.0], [3.0, 0.5], [3.0, 4.0]], result)


def test_builder_later_path_leg_starts_nearest_the_last_point(mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = route_builder(mocker)

    result = builder.leg(1, PathLeg("ring", (100.0, 50.0)), np.array([[0.0, 0.0], [52.0, -3.0]]), 25.0)

    np.testing.assert_allclose([[52.0, 0.0], [76.5, 0.0], [100.0, 1.0], [100.0, 25.5], [100.0, 50.0]], result)


def test_builder_path_rejects_an_unknown_path(mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = route_builder(mocker)

    with pytest.raises(LayoutFormatError) as error_info:
        builder.path(2, PathLeg("shelf_loop"))

    assert "layout.anchors.benchmark_route.legs[2]: names no path: 'shelf_loop', known ['bent', 'ring']" == str(
        error_info.value
    )


def test_builder_anchor_position_rejects_an_unknown_anchor(mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = route_builder(mocker)

    with pytest.raises(LayoutFormatError) as error_info:
        builder.anchor_position(3, "mud_start")

    assert "layout.anchors.benchmark_route.legs[3]: names no anchor: 'mud_start'" == str(error_info.value)


def test_builder_anchor_position_is_the_anchors_x_and_y(mocker: pytest_mock.MockerFixture) -> None:
    builder, _ = route_builder(mocker)

    assert (60.0, 40.0) == builder.anchor_position(0, "gate")


def test_builder_build_chains_the_legs_into_numbered_waypoints(mocker: pytest_mock.MockerFixture) -> None:
    builder, placer = route_builder(mocker)
    route = BenchmarkRoute(4.0, (PathLeg("bent"), AnchorLeg(("pad",)), AnchorLeg(("pad", "gate"))))

    result = builder.build(route)

    names, waypoints = placer.chain.call_args.args
    assert tuple(f"benchmark_route_{index:03d}" for index in range(5)) == names
    np.testing.assert_allclose([[0.0, 0.0], [3.0, 0.5], [3.0, 4.0], [50.0, 50.0], [60.0, 40.0]], waypoints)
    assert placer.chain.return_value == result
