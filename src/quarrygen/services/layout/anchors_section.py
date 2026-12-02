from typing import Any

from quarrygen.constants import (
    COURSE_MIN_POINTS,
    LAYOUT_ANCHORS_KEY,
    LAYOUT_BENCHMARK_ROUTE_KEY,
    LAYOUT_BOOM_GATE_KEY,
    LAYOUT_CLOCKWISE,
    LAYOUT_COUNTERCLOCKWISE,
    LAYOUT_COURSES_KEY,
    LAYOUT_DIRECTION_KEY,
    LAYOUT_DISTANCE_KEY,
    LAYOUT_ENTRANCE_KEY,
    LAYOUT_EXIT_GATE_KEY,
    LAYOUT_FREE_ROAM_START_KEY,
    LAYOUT_HEAP_KEY,
    LAYOUT_LEGS_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_PATH_KEY,
    LAYOUT_PICK_UP_KEY,
    LAYOUT_POINTS_KEY,
    LAYOUT_POSITION_KEY,
    LAYOUT_SPACING_KEY,
    LAYOUT_START_MAX_SLOPE_KEY,
    LAYOUT_TO_KEY,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    AnchorLeg,
    Anchors,
    BenchmarkRoute,
    Course,
    EntranceAnchors,
    NamedPoint,
    PathLeg,
    PickUp,
    Point2,
)


class AnchorsReader:
    def read(self, fields: LayoutFields) -> Anchors:
        return Anchors(
            fields.positive_number(LAYOUT_START_MAX_SLOPE_KEY),
            self._entrance(fields.section(LAYOUT_ENTRANCE_KEY)),
            self._courses(fields),
            self._pick_up(fields.section(LAYOUT_PICK_UP_KEY)),
            self._benchmark_route(fields.section(LAYOUT_BENCHMARK_ROUTE_KEY)),
        )

    @staticmethod
    def _entrance(fields: LayoutFields) -> EntranceAnchors:
        return EntranceAnchors(
            fields.non_negative_number(LAYOUT_BOOM_GATE_KEY),
            fields.non_negative_number(LAYOUT_FREE_ROAM_START_KEY),
        )

    def _courses(self, fields: LayoutFields) -> tuple[Course, ...]:
        courses = tuple(self._course(course) for course in fields.sections(LAYOUT_COURSES_KEY))
        fields.check_unique(LAYOUT_COURSES_KEY, tuple(course.name for course in courses))
        return courses

    @staticmethod
    def _course(fields: LayoutFields) -> Course:
        points = tuple(
            NamedPoint(point.text(LAYOUT_NAME_KEY), point.pair(LAYOUT_POSITION_KEY))
            for point in fields.sections(LAYOUT_POINTS_KEY)
        )
        if len(points) < COURSE_MIN_POINTS:
            raise LayoutFormatError(
                fields.child_path(LAYOUT_POINTS_KEY), f"needs at least {COURSE_MIN_POINTS} points, has {len(points)}"
            )
        fields.check_unique(LAYOUT_POINTS_KEY, tuple(point.name for point in points))
        return Course(fields.text(LAYOUT_NAME_KEY), points)

    @staticmethod
    def _pick_up(fields: LayoutFields) -> PickUp:
        return PickUp(
            fields.text(LAYOUT_NAME_KEY),
            fields.text(LAYOUT_HEAP_KEY),
            fields.non_negative_number(LAYOUT_DISTANCE_KEY),
            fields.pair(LAYOUT_EXIT_GATE_KEY),
        )

    def _benchmark_route(self, fields: LayoutFields) -> BenchmarkRoute:
        legs = tuple(self._leg(leg) for leg in fields.sections(LAYOUT_LEGS_KEY))
        if not legs:
            raise LayoutFormatError(fields.child_path(LAYOUT_LEGS_KEY), "needs at least 1 leg")
        return BenchmarkRoute(fields.positive_number(LAYOUT_SPACING_KEY), legs)

    def _leg(self, fields: LayoutFields) -> PathLeg | AnchorLeg:
        if fields.has(LAYOUT_ANCHORS_KEY):
            return AnchorLeg(fields.texts(LAYOUT_ANCHORS_KEY))
        return PathLeg(fields.text(LAYOUT_PATH_KEY), self._to(fields), self._clockwise(fields))

    @staticmethod
    def _to(fields: LayoutFields) -> Point2 | None:
        if not fields.has(LAYOUT_TO_KEY):
            return None
        return fields.pair(LAYOUT_TO_KEY)

    @staticmethod
    def _clockwise(fields: LayoutFields) -> bool | None:
        if not fields.has(LAYOUT_DIRECTION_KEY):
            return None
        return fields.choice(LAYOUT_DIRECTION_KEY, (LAYOUT_CLOCKWISE, LAYOUT_COUNTERCLOCKWISE)) == LAYOUT_CLOCKWISE


class AnchorsWriter:
    def write(self, anchors: Anchors) -> dict[str, Any]:
        return {
            LAYOUT_START_MAX_SLOPE_KEY: anchors.start_max_slope,
            LAYOUT_ENTRANCE_KEY: {
                LAYOUT_BOOM_GATE_KEY: anchors.entrance.boom_gate,
                LAYOUT_FREE_ROAM_START_KEY: anchors.entrance.free_roam_start,
            },
            LAYOUT_COURSES_KEY: [self._course(course) for course in anchors.courses],
            LAYOUT_PICK_UP_KEY: {
                LAYOUT_NAME_KEY: anchors.pick_up.name,
                LAYOUT_HEAP_KEY: anchors.pick_up.heap,
                LAYOUT_DISTANCE_KEY: anchors.pick_up.distance,
                LAYOUT_EXIT_GATE_KEY: list(anchors.pick_up.exit_gate),
            },
            LAYOUT_BENCHMARK_ROUTE_KEY: {
                LAYOUT_SPACING_KEY: anchors.benchmark_route.spacing,
                LAYOUT_LEGS_KEY: [self._leg(leg) for leg in anchors.benchmark_route.legs],
            },
        }

    @staticmethod
    def _course(course: Course) -> dict[str, Any]:
        return {
            LAYOUT_NAME_KEY: course.name,
            LAYOUT_POINTS_KEY: [
                {LAYOUT_NAME_KEY: point.name, LAYOUT_POSITION_KEY: list(point.position)} for point in course.points
            ],
        }

    @staticmethod
    def _leg(leg: PathLeg | AnchorLeg) -> dict[str, Any]:
        if isinstance(leg, AnchorLeg):
            return {LAYOUT_ANCHORS_KEY: list(leg.anchors)}
        values: dict[str, Any] = {LAYOUT_PATH_KEY: leg.path}
        if leg.to is not None:
            values[LAYOUT_TO_KEY] = list(leg.to)
        if leg.clockwise is not None:
            values[LAYOUT_DIRECTION_KEY] = LAYOUT_CLOCKWISE if leg.clockwise else LAYOUT_COUNTERCLOCKWISE
        return values
