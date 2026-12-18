from typing import Any

from quarrygen.constants import (
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_BAND_WIDTH_KEY,
    LAYOUT_BLEND_KEY,
    LAYOUT_CLEARANCE_KEY,
    LAYOUT_FENCE_LENGTH_KEY,
    LAYOUT_FENCE_OFFSET_KEY,
    LAYOUT_MAX_GRADE_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_POINTS_KEY,
    LAYOUT_RADIUS_KEY,
    LAYOUT_ROAD_CLEARANCE_KEY,
    LAYOUT_SIGN_DISTANCE_KEY,
    LAYOUT_SIGN_OFFSET_KEY,
    LAYOUT_SURFACE_KEY,
    LAYOUT_TRAIL_KEY,
    LAYOUT_VIEWPOINTS_KEY,
    LAYOUT_WIDTH_KEY,
    MAX_ROAD_GRADE,
    TRAIL_MIN_POINTS,
)
from quarrygen.services.layout.layout_fields import LayoutFields
from quarrygen.services.layout.quarry_layout import Forest, Trail, Viewpoint


class ForestReader:
    def read(self, fields: LayoutFields) -> Forest:
        return Forest(
            fields.non_negative_number(LAYOUT_ROAD_CLEARANCE_KEY),
            fields.positive_number(LAYOUT_BAND_WIDTH_KEY),
            self._trail(fields.section(LAYOUT_TRAIL_KEY)),
            self._viewpoints(fields),
        )

    @staticmethod
    def _trail(fields: LayoutFields) -> Trail:
        return Trail(
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.non_negative_number(LAYOUT_CLEARANCE_KEY),
            fields.points(LAYOUT_POINTS_KEY, TRAIL_MIN_POINTS),
            fields.text(LAYOUT_SURFACE_KEY),
            fields.number_strictly_between(LAYOUT_MAX_GRADE_KEY, 0.0, MAX_ROAD_GRADE),
            fields.positive_number(LAYOUT_BLEND_KEY),
        )

    def _viewpoints(self, fields: LayoutFields) -> tuple[Viewpoint, ...]:
        viewpoints = tuple(self._viewpoint(viewpoint) for viewpoint in fields.sections(LAYOUT_VIEWPOINTS_KEY))
        fields.check_unique(LAYOUT_VIEWPOINTS_KEY, tuple(viewpoint.name for viewpoint in viewpoints))
        return viewpoints

    @staticmethod
    def _viewpoint(fields: LayoutFields) -> Viewpoint:
        return Viewpoint(
            fields.text(LAYOUT_NAME_KEY),
            fields.number(LAYOUT_ANGLE_DEGREES_KEY),
            fields.positive_number(LAYOUT_RADIUS_KEY),
            fields.positive_number(LAYOUT_FENCE_LENGTH_KEY),
            fields.number(LAYOUT_FENCE_OFFSET_KEY),
            fields.positive_number(LAYOUT_SIGN_DISTANCE_KEY),
            fields.number(LAYOUT_SIGN_OFFSET_KEY),
        )


class ForestWriter:
    def write(self, forest: Forest) -> dict[str, Any]:
        return {
            LAYOUT_ROAD_CLEARANCE_KEY: forest.road_clearance,
            LAYOUT_BAND_WIDTH_KEY: forest.band_width,
            LAYOUT_TRAIL_KEY: {
                LAYOUT_WIDTH_KEY: forest.trail.width,
                LAYOUT_CLEARANCE_KEY: forest.trail.clearance,
                LAYOUT_POINTS_KEY: [list(point) for point in forest.trail.points],
                LAYOUT_SURFACE_KEY: forest.trail.surface,
                LAYOUT_MAX_GRADE_KEY: forest.trail.max_grade,
                LAYOUT_BLEND_KEY: forest.trail.blend,
            },
            LAYOUT_VIEWPOINTS_KEY: [self._viewpoint(viewpoint) for viewpoint in forest.viewpoints],
        }

    @staticmethod
    def _viewpoint(viewpoint: Viewpoint) -> dict[str, Any]:
        return {
            LAYOUT_NAME_KEY: viewpoint.name,
            LAYOUT_ANGLE_DEGREES_KEY: viewpoint.angle_degrees,
            LAYOUT_RADIUS_KEY: viewpoint.radius,
            LAYOUT_FENCE_LENGTH_KEY: viewpoint.fence_length,
            LAYOUT_FENCE_OFFSET_KEY: viewpoint.fence_offset,
            LAYOUT_SIGN_DISTANCE_KEY: viewpoint.sign_distance,
            LAYOUT_SIGN_OFFSET_KEY: viewpoint.sign_offset,
        }
