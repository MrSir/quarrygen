from typing import Any

from quarrygen.constants import (
    ENTRANCE_ROAD_MIN_POINTS,
    GEOMETRY_EPSILON,
    LANDSCAPE_MAX_FACE_SLOPE,
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_CLOCKWISE,
    LAYOUT_COUNTERCLOCKWISE,
    LAYOUT_CROSSFALL_KEY,
    LAYOUT_CUT_SLOPE_KEY,
    LAYOUT_DETOURS_KEY,
    LAYOUT_DIRECTION_KEY,
    LAYOUT_EDGE_VERGE_KEY,
    LAYOUT_ENTRANCE_RAMP_KEY,
    LAYOUT_ENTRANCE_ROAD_KEY,
    LAYOUT_FACE_OFFSET_KEY,
    LAYOUT_FILL_SLOPE_KEY,
    LAYOUT_FLOOR_RAMP_KEY,
    LAYOUT_GRADE_KEY,
    LAYOUT_LINK_LENGTH_KEY,
    LAYOUT_OFFSET_KEY,
    LAYOUT_POINTS_KEY,
    LAYOUT_RAMP_BENCH_KEY,
    LAYOUT_RAMP_SURFACE_KEY,
    LAYOUT_RIM_ROAD_KEY,
    LAYOUT_ROAD_SURFACE_KEY,
    LAYOUT_SHELF_LOOP_KEY,
    LAYOUT_SHOULDER_KEY,
    LAYOUT_SLOPE_KEY,
    LAYOUT_SMOOTHING_LENGTH_KEY,
    LAYOUT_SPREAD_DEGREES_KEY,
    LAYOUT_START_ANGLE_DEGREES_KEY,
    LAYOUT_SURFACES_KEY,
    LAYOUT_WALL_VERGE_KEY,
    LAYOUT_WIDTH_KEY,
    MAX_BENCH_VERGE,
    MAX_ROAD_GRADE,
)
from quarrygen.services.layout.layout_fields import LayoutFields
from quarrygen.services.layout.quarry_layout import (
    EntranceRoad,
    Ramp,
    RampBench,
    RimRoad,
    RoadDetour,
    Roads,
    RoadSurfaces,
    ShelfLoop,
    Shoulder,
)


class RoadsReader:
    def read(self, fields: LayoutFields) -> Roads:
        return Roads(
            self._surfaces(fields.section(LAYOUT_SURFACES_KEY)),
            fields.number_strictly_between(LAYOUT_CROSSFALL_KEY, -GEOMETRY_EPSILON, MAX_ROAD_GRADE),
            self._shoulder(fields.section(LAYOUT_SHOULDER_KEY)),
            fields.positive_number(LAYOUT_SMOOTHING_LENGTH_KEY),
            fields.positive_number(LAYOUT_LINK_LENGTH_KEY),
            self._rim_road(fields.section(LAYOUT_RIM_ROAD_KEY)),
            self._entrance_road(fields.section(LAYOUT_ENTRANCE_ROAD_KEY)),
            self._shelf_loop(fields.section(LAYOUT_SHELF_LOOP_KEY)),
            self._ramp(fields.section(LAYOUT_ENTRANCE_RAMP_KEY)),
            self._ramp(fields.section(LAYOUT_FLOOR_RAMP_KEY)),
            self._bench(fields.section(LAYOUT_RAMP_BENCH_KEY)) if fields.has(LAYOUT_RAMP_BENCH_KEY) else None,
        )

    @staticmethod
    def _surfaces(fields: LayoutFields) -> RoadSurfaces:
        return RoadSurfaces(fields.text(LAYOUT_ROAD_SURFACE_KEY), fields.text(LAYOUT_RAMP_SURFACE_KEY))

    @staticmethod
    def _shoulder(fields: LayoutFields) -> Shoulder:
        return Shoulder(
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.positive_number(LAYOUT_SLOPE_KEY),
            fields.positive_number(LAYOUT_CUT_SLOPE_KEY) if fields.has(LAYOUT_CUT_SLOPE_KEY) else None,
        )

    @staticmethod
    def _rim_road(fields: LayoutFields) -> RimRoad:
        return RimRoad(fields.positive_number(LAYOUT_WIDTH_KEY), fields.positive_number(LAYOUT_OFFSET_KEY))

    @staticmethod
    def _entrance_road(fields: LayoutFields) -> EntranceRoad:
        return EntranceRoad(
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.points(LAYOUT_POINTS_KEY, ENTRANCE_ROAD_MIN_POINTS),
        )

    def _shelf_loop(self, fields: LayoutFields) -> ShelfLoop:
        detours = fields.sections(LAYOUT_DETOURS_KEY) if fields.has(LAYOUT_DETOURS_KEY) else ()
        return ShelfLoop(
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.optional_number(LAYOUT_OFFSET_KEY, 0.0),
            tuple(self._detour(detour) for detour in detours),
            fields.positive_number(LAYOUT_FILL_SLOPE_KEY) if fields.has(LAYOUT_FILL_SLOPE_KEY) else None,
        )

    @staticmethod
    def _detour(fields: LayoutFields) -> RoadDetour:
        return RoadDetour(
            fields.number(LAYOUT_ANGLE_DEGREES_KEY),
            fields.positive_number(LAYOUT_SPREAD_DEGREES_KEY),
            fields.number(LAYOUT_OFFSET_KEY),
        )

    @staticmethod
    def _bench(fields: LayoutFields) -> RampBench:
        return RampBench(
            fields.number_between(LAYOUT_WALL_VERGE_KEY, 0.0, MAX_BENCH_VERGE),
            fields.number_between(LAYOUT_EDGE_VERGE_KEY, 0.0, MAX_BENCH_VERGE),
            fields.number_strictly_between(LAYOUT_FILL_SLOPE_KEY, 0.0, LANDSCAPE_MAX_FACE_SLOPE),
        )

    @staticmethod
    def _ramp(fields: LayoutFields) -> Ramp:
        return Ramp(
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.number_strictly_between(LAYOUT_GRADE_KEY, 0.0, MAX_ROAD_GRADE),
            fields.number(LAYOUT_START_ANGLE_DEGREES_KEY),
            fields.choice(LAYOUT_DIRECTION_KEY, (LAYOUT_CLOCKWISE, LAYOUT_COUNTERCLOCKWISE)) == LAYOUT_CLOCKWISE,
            fields.number(LAYOUT_FACE_OFFSET_KEY),
        )


class RoadsWriter:
    def write(self, roads: Roads) -> dict[str, Any]:
        values: dict[str, Any] = {
            LAYOUT_SURFACES_KEY: {
                LAYOUT_ROAD_SURFACE_KEY: roads.surfaces.road,
                LAYOUT_RAMP_SURFACE_KEY: roads.surfaces.ramp,
            },
            LAYOUT_CROSSFALL_KEY: roads.crossfall,
            LAYOUT_SHOULDER_KEY: self._shoulder(roads.shoulder),
            LAYOUT_SMOOTHING_LENGTH_KEY: roads.smoothing_length,
            LAYOUT_LINK_LENGTH_KEY: roads.link_length,
            LAYOUT_RIM_ROAD_KEY: {LAYOUT_WIDTH_KEY: roads.rim_road.width, LAYOUT_OFFSET_KEY: roads.rim_road.offset},
            LAYOUT_ENTRANCE_ROAD_KEY: {
                LAYOUT_WIDTH_KEY: roads.entrance_road.width,
                LAYOUT_POINTS_KEY: [list(point) for point in roads.entrance_road.points],
            },
            LAYOUT_SHELF_LOOP_KEY: self._shelf_loop(roads.shelf_loop),
            LAYOUT_ENTRANCE_RAMP_KEY: self._ramp(roads.entrance_ramp),
            LAYOUT_FLOOR_RAMP_KEY: self._ramp(roads.floor_ramp),
        }
        if roads.ramp_bench is not None:
            values[LAYOUT_RAMP_BENCH_KEY] = {
                LAYOUT_WALL_VERGE_KEY: roads.ramp_bench.wall_verge,
                LAYOUT_EDGE_VERGE_KEY: roads.ramp_bench.edge_verge,
                LAYOUT_FILL_SLOPE_KEY: roads.ramp_bench.fill_slope,
            }
        return values

    @staticmethod
    def _shoulder(shoulder: Shoulder) -> dict[str, Any]:
        values: dict[str, Any] = {LAYOUT_WIDTH_KEY: shoulder.width, LAYOUT_SLOPE_KEY: shoulder.slope}
        if shoulder.cut_slope is not None:
            values[LAYOUT_CUT_SLOPE_KEY] = shoulder.cut_slope
        return values

    @staticmethod
    def _shelf_loop(loop: ShelfLoop) -> dict[str, Any]:
        values: dict[str, Any] = {LAYOUT_WIDTH_KEY: loop.width}
        if loop.offset != 0.0:
            values[LAYOUT_OFFSET_KEY] = loop.offset
        if loop.detours:
            values[LAYOUT_DETOURS_KEY] = [
                {
                    LAYOUT_ANGLE_DEGREES_KEY: detour.angle_degrees,
                    LAYOUT_SPREAD_DEGREES_KEY: detour.spread_degrees,
                    LAYOUT_OFFSET_KEY: detour.offset,
                }
                for detour in loop.detours
            ]
        if loop.fill_slope is not None:
            values[LAYOUT_FILL_SLOPE_KEY] = loop.fill_slope
        return values

    @staticmethod
    def _ramp(ramp: Ramp) -> dict[str, Any]:
        return {
            LAYOUT_WIDTH_KEY: ramp.width,
            LAYOUT_GRADE_KEY: ramp.grade,
            LAYOUT_START_ANGLE_DEGREES_KEY: ramp.start_angle_degrees,
            LAYOUT_DIRECTION_KEY: LAYOUT_CLOCKWISE if ramp.clockwise else LAYOUT_COUNTERCLOCKWISE,
            LAYOUT_FACE_OFFSET_KEY: ramp.face_offset,
        }
