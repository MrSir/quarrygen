import math

import numpy as np

from quarrygen.constants import (
    ANCHOR_EXIT_GATE_SUFFIX,
    ANCHOR_HEADING_STEP,
    ANCHOR_NAME_SEPARATOR,
    ANCHOR_SIGN_SUFFIX,
    ANCHOR_START_GATE_SUFFIX,
    ANCHOR_START_SUFFIX,
    ANCHOR_TOP_GATE_SUFFIX,
    LAYOUT_ANCHORS_KEY,
    LAYOUT_BOOM_GATE_KEY,
    LAYOUT_FREE_ROAM_START_KEY,
    LAYOUT_HEAP_KEY,
    LAYOUT_LONG_SIDE_KEY,
    LAYOUT_PICK_UP_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_START_MAX_SLOPE_KEY,
    QUARTER_TURN_DEGREES,
)
from quarrygen.services.anchors.anchor import Anchor, AnchorPlacer, heading_degrees
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry
from quarrygen.services.forest.forest_mask import ViewpointGeometry
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline import point_at
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import Course, EntranceAnchors, LongSide, PickUp, SpoilHeap
from quarrygen.services.roads.road import Road


class ClimbAnchors:
    def __init__(self, placer: AnchorPlacer) -> None:
        self._placer = placer

    def build(self, geometry: ClimbLaneGeometry) -> tuple[Anchor, ...]:
        line = geometry.line
        yaw = line.uphill_yaw_degrees()
        name = geometry.lane.name
        stations = np.array([geometry.start_station(), geometry.last_station(), geometry.top_station()])
        start, start_gate, top_gate = line.points(stations)
        return (
            self._placer.place(name + ANCHOR_START_SUFFIX, start, yaw),
            self._placer.place(name + ANCHOR_START_GATE_SUFFIX, start_gate, yaw),
            self._placer.place(name + ANCHOR_TOP_GATE_SUFFIX, top_gate, yaw),
        )


class CourseAnchors:
    def __init__(self, placer: AnchorPlacer) -> None:
        self._placer = placer

    def build(self, course: Course) -> tuple[Anchor, ...]:
        return self._placer.chain(
            tuple(course.name + ANCHOR_NAME_SEPARATOR + point.name for point in course.points),
            np.array([point.position for point in course.points], dtype=np.float64),
        )


class PickUpAnchors:
    def __init__(self, placer: AnchorPlacer, heaps: tuple[SpoilHeap, ...]) -> None:
        self._placer = placer
        self._heaps = heaps

    def build(self, pick_up: PickUp) -> tuple[Anchor, ...]:
        heap = self.heap(pick_up)
        angle = self.long_side(heap).angle_degrees
        direction = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
        start = np.array(heap.centre) + pick_up.distance * direction
        exit_gate = np.array(pick_up.exit_gate)
        return (
            self._placer.place(pick_up.name + ANCHOR_START_SUFFIX, start, angle + QUARTER_TURN_DEGREES),
            self._placer.place(pick_up.name + ANCHOR_EXIT_GATE_SUFFIX, exit_gate, heading_degrees(start, exit_gate)),
        )

    def heap(self, pick_up: PickUp) -> SpoilHeap:
        for heap in self._heaps:
            if heap.name == pick_up.heap:
                return heap
        raise LayoutFormatError(self._heap_path(), f"names no spoil heap: {pick_up.heap!r}")

    def long_side(self, heap: SpoilHeap) -> LongSide:
        if heap.long_side is None:
            raise LayoutFormatError(self._heap_path(), f"spoil heap {heap.name!r} has no {LAYOUT_LONG_SIDE_KEY}")
        return heap.long_side

    @staticmethod
    def _heap_path() -> str:
        return f"{LAYOUT_ROOT_NAME}.{LAYOUT_ANCHORS_KEY}.{LAYOUT_PICK_UP_KEY}.{LAYOUT_HEAP_KEY}"


class EntranceAnchorBuilder:
    def __init__(self, placer: AnchorPlacer, road: Road) -> None:
        self._placer = placer
        self._road = road

    def build(self, entrance: EntranceAnchors) -> tuple[Anchor, ...]:
        return (
            self.along(LAYOUT_BOOM_GATE_KEY, entrance.boom_gate),
            self.along(LAYOUT_FREE_ROAM_START_KEY, entrance.free_roam_start),
        )

    def along(self, name: str, station: float) -> Anchor:
        centreline = self._road.centreline
        position = point_at(centreline, station)
        return self._placer.place(
            name,
            position,
            heading_degrees(
                point_at(centreline, station - ANCHOR_HEADING_STEP), point_at(centreline, station + ANCHOR_HEADING_STEP)
            ),
        )


class ViewpointAnchors:
    def __init__(self, placer: AnchorPlacer, pit_centre: FloatArray) -> None:
        self._placer = placer
        self._pit_centre = pit_centre

    def build(self, viewpoint: ViewpointGeometry) -> Anchor:
        return self._placer.place(
            viewpoint.viewpoint.name, viewpoint.rim_point, heading_degrees(viewpoint.rim_point, self._pit_centre)
        )

    def sign(self, viewpoint: ViewpointGeometry) -> Anchor:
        towards_trail = viewpoint.trail_point - viewpoint.rim_point
        along = towards_trail / np.linalg.norm(towards_trail)
        side = np.array([-along[1], along[0]])
        position = (
            viewpoint.rim_point + along * viewpoint.viewpoint.sign_distance + side * viewpoint.viewpoint.sign_offset
        )
        return self._placer.place(
            viewpoint.viewpoint.name + ANCHOR_SIGN_SUFFIX,
            position,
            heading_degrees(viewpoint.rim_point, viewpoint.trail_point),
        )


class StartSlopeCheck:
    def __init__(self, placer: AnchorPlacer, max_slope: float) -> None:
        self._placer = placer
        self._max_slope = max_slope

    def check(self, starts: tuple[Anchor, ...]) -> None:
        for start in starts:
            slope = self._placer.slope(np.array([start.x, start.y]))
            if slope > self._max_slope:
                raise ValueError(
                    f"anchor {start.name}: ground slope {slope:.3f} is steeper than "
                    f"{LAYOUT_START_MAX_SLOPE_KEY} {self._max_slope}"
                )
