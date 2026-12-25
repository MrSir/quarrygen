import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.anchors.anchor import Anchor, heading_degrees
from quarrygen.services.anchors.area_anchors import (
    ClimbAnchors,
    CourseAnchors,
    EntranceAnchorBuilder,
    PickUpAnchors,
    StartSlopeCheck,
    ViewpointAnchors,
)
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry, LaneLine, LaneSection
from quarrygen.services.forest.forest_mask import ViewpointGeometry
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Anchors,
    ClimbLane,
    EntranceAnchors,
    Features,
    LaneFace,
    PickUp,
    Viewpoint,
)
from tests.constants.build import ANCHOR_START_MAX_SLOPE
from tests.constants.climbs import LANE_ORIGIN, LANE_SECTIONS, LANE_TEST
from tests.constants.features import FEATURE_PICK_UP_HEAP


def placer(mocker: pytest_mock.MockerFixture) -> Any:
    anchor_placer = mocker.MagicMock()
    anchor_placer.place.side_effect = lambda name, position, yaw: (name, tuple(position), yaw)
    return anchor_placer


def lane_geometry() -> ClimbLaneGeometry:
    lane = ClimbLane(LANE_TEST[0], LANE_TEST[1], (LaneFace(0, 0.0), LaneFace(1, 0.0)), *LANE_TEST[2:])
    return ClimbLaneGeometry(
        lane,
        LaneLine(np.asarray(LANE_ORIGIN), np.array([0.6, -0.8])),
        tuple(LaneSection(*section) for section in LANE_SECTIONS),
    )


def lane_point(station: float) -> tuple[float, float]:
    return (LANE_ORIGIN[0] + 0.6 * station, LANE_ORIGIN[1] - 0.8 * station)


def anchor(name: str, slope: float) -> Anchor:
    return Anchor(name, slope, 0.0, 0.0, 0.0)


def test_climb_anchors_put_the_start_the_start_gate_and_the_top_gate_on_the_lane_line(
    mocker: pytest_mock.MockerFixture,
) -> None:
    geometry = lane_geometry()
    yaw = geometry.line.uphill_yaw_degrees()

    result = ClimbAnchors(placer(mocker)).build(geometry)

    assert [
        ("test_lane_start", pytest.approx(lane_point(geometry.start_station())), yaw),
        ("test_lane_start_gate", pytest.approx(lane_point(geometry.last_station())), yaw),
        ("test_lane_top_gate", pytest.approx(lane_point(geometry.top_station())), yaw),
    ] == list(result)


def test_course_anchors_chain_the_course_points_named_after_the_course(
    anchors: Anchors, mocker: pytest_mock.MockerFixture
) -> None:
    course_placer = mocker.MagicMock()
    course = anchors.courses[0]

    result = CourseAnchors(course_placer).build(course)

    names, positions = course_placer.chain.call_args.args
    assert ("balance_start", "balance_lane_start", "balance_lane_end") == names
    np.testing.assert_allclose([point.position for point in course.points], positions)
    assert course_placer.chain.return_value == result


def test_pick_up_anchors_start_on_the_heaps_long_side_facing_across_it(
    features: Features, anchors: Anchors, mocker: pytest_mock.MockerFixture
) -> None:
    pick_up = anchors.pick_up
    _, centre, *_ = FEATURE_PICK_UP_HEAP
    start = (centre[0] + pick_up.distance, centre[1])

    result = PickUpAnchors(placer(mocker), features.spoil_heaps.heaps).build(pick_up)

    assert [
        ("pick_up_start", pytest.approx(start), 90.0),
        (
            "pick_up_exit_gate",
            pick_up.exit_gate,
            pytest.approx(heading_degrees(np.asarray(start), np.asarray(pick_up.exit_gate))),
        ),
    ] == list(result)


@pytest.mark.parametrize("angle", [30.0, -120.0])
def test_pick_up_anchors_follow_the_long_side_angle(
    angle: float, features: Features, anchors: Anchors, mocker: pytest_mock.MockerFixture
) -> None:
    heap = features.spoil_heaps.heaps[0]
    assert heap.long_side is not None
    turned = dataclasses.replace(heap, long_side=dataclasses.replace(heap.long_side, angle_degrees=angle))
    direction = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])

    start: Any = PickUpAnchors(placer(mocker), (turned,)).build(anchors.pick_up)[0]

    np.testing.assert_allclose(np.asarray(heap.centre) + anchors.pick_up.distance * direction, start[1])
    assert angle + 90.0 == pytest.approx(start[2])


def test_pick_up_anchors_heap_finds_the_named_heap(features: Features, mocker: pytest_mock.MockerFixture) -> None:
    pick_up = PickUp("pick_up", "north_heap", 1.0, (0.0, 0.0))

    assert features.spoil_heaps.heaps[1] == PickUpAnchors(placer(mocker), features.spoil_heaps.heaps).heap(pick_up)


def test_pick_up_anchors_heap_rejects_an_unknown_heap(features: Features, mocker: pytest_mock.MockerFixture) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        PickUpAnchors(placer(mocker), features.spoil_heaps.heaps).heap(PickUp("pick_up", "west", 1.0, (0.0, 0.0)))

    assert "layout.anchors.pick_up.heap: names no spoil heap: 'west'" == str(error_info.value)


def test_pick_up_anchors_long_side_rejects_a_heap_without_one(
    features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        PickUpAnchors(placer(mocker), features.spoil_heaps.heaps).long_side(features.spoil_heaps.heaps[1])

    assert "layout.anchors.pick_up.heap: spoil heap 'north_heap' has no long_side" == str(error_info.value)


def test_entrance_anchor_builder_along_places_an_anchor_at_the_station_facing_along_the_road(
    mocker: pytest_mock.MockerFixture,
) -> None:
    road = mocker.MagicMock()
    road.centreline = np.array([[0.0, 0.0], [0.0, 50.0], [50.0, 50.0]])

    result = EntranceAnchorBuilder(placer(mocker), road).along("gate", 20.0)

    assert ("gate", pytest.approx((0.0, 20.0)), pytest.approx(90.0)) == result


def test_entrance_anchor_builder_along_faces_the_way_round_a_bend(mocker: pytest_mock.MockerFixture) -> None:
    road = mocker.MagicMock()
    road.centreline = np.array([[0.0, 0.0], [0.0, 50.0], [50.0, 50.0]])

    result = EntranceAnchorBuilder(placer(mocker), road).along("gate", 50.0)

    assert ("gate", pytest.approx((0.0, 50.0)), pytest.approx(45.0)) == result


def test_entrance_anchor_builder_build_places_the_boom_gate_then_the_free_roam_start(
    mocker: pytest_mock.MockerFixture,
) -> None:
    road = mocker.MagicMock()
    road.centreline = np.array([[0.0, 0.0], [0.0, 100.0]])

    result = EntranceAnchorBuilder(placer(mocker), road).build(EntranceAnchors(30.0, 70.0))

    assert [
        ("boom_gate", pytest.approx((0.0, 30.0)), pytest.approx(90.0)),
        ("free_roam_start", pytest.approx((0.0, 70.0)), pytest.approx(90.0)),
    ] == list(result)


def test_viewpoint_anchors_face_the_pit_centre_from_the_rim_point(mocker: pytest_mock.MockerFixture) -> None:
    viewpoint = ViewpointGeometry(
        Viewpoint("east_viewpoint", 0.0, 8.0, 12.0, 4.5, 9.5, 1.8),
        np.array([300.0, 250.0]),
        np.zeros(2),
        np.zeros((2, 2)),
    )

    result = ViewpointAnchors(placer(mocker), np.array([250.0, 250.0])).build(viewpoint)

    assert ("east_viewpoint", (300.0, 250.0), pytest.approx(180.0)) == result


def test_viewpoint_anchors_put_the_sign_beside_the_spur_facing_the_trail(mocker: pytest_mock.MockerFixture) -> None:
    viewpoint = ViewpointGeometry(
        Viewpoint("east_viewpoint", 0.0, 8.0, 12.0, 4.5, 9.5, 1.8),
        np.array([300.0, 250.0]),
        np.array([300.0, 280.0]),
        np.zeros((2, 2)),
    )

    result = ViewpointAnchors(placer(mocker), np.array([250.0, 250.0])).sign(viewpoint)

    assert ("east_viewpoint_sign", pytest.approx((298.2, 259.5)), pytest.approx(90.0)) == result


def test_start_slope_check_accepts_starts_at_or_under_the_limit(mocker: pytest_mock.MockerFixture) -> None:
    slope_placer = mocker.MagicMock()
    slope_placer.slope.side_effect = lambda position: float(position[0])

    StartSlopeCheck(slope_placer, ANCHOR_START_MAX_SLOPE).check((
        anchor("flat", 0.0),
        anchor("edge", ANCHOR_START_MAX_SLOPE),
    ))

    assert [[0.0, 0.0], [ANCHOR_START_MAX_SLOPE, 0.0]] == [
        call.args[0].tolist() for call in slope_placer.slope.call_args_list
    ]


def test_start_slope_check_rejects_a_start_on_steeper_ground(mocker: pytest_mock.MockerFixture) -> None:
    slope_placer = mocker.MagicMock()
    slope_placer.slope.side_effect = lambda position: float(position[0])

    with pytest.raises(ValueError, match=r"^anchor steep: ground slope 0\.200 is steeper than start_max_slope 0\.05$"):
        StartSlopeCheck(slope_placer, ANCHOR_START_MAX_SLOPE).check((anchor("flat", 0.0), anchor("steep", 0.2)))
