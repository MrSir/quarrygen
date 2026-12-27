from typing import Any

from quarrygen.constants import (
    LAYOUT_ANGLE_DEGREES_KEY,
    LAYOUT_BANK_SLOPE_KEY,
    LAYOUT_BLEND_KEY,
    LAYOUT_CREST_RADIUS_KEY,
    LAYOUT_FACE_KEY,
    LAYOUT_FACE_NAMES,
    LAYOUT_FACES_KEY,
    LAYOUT_FOOT_OFFSET_KEY,
    LAYOUT_FOOT_RADIUS_KEY,
    LAYOUT_GRADE_KEY,
    LAYOUT_LANES_KEY,
    LAYOUT_NAME_KEY,
    LAYOUT_RUN_IN_KEY,
    LAYOUT_RUN_OUT_KEY,
    LAYOUT_SURFACE_KEY,
    LAYOUT_WIDTH_KEY,
    MAX_CLIMB_GRADE,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import ClimbLane, Climbs, LaneFace


class ClimbsReader:
    def read(self, fields: LayoutFields) -> Climbs:
        lanes = tuple(self._lane(lane) for lane in fields.sections(LAYOUT_LANES_KEY))
        if not lanes:
            raise LayoutFormatError(fields.child_path(LAYOUT_LANES_KEY), "needs at least 1 lane")
        fields.check_unique(LAYOUT_LANES_KEY, tuple(lane.name for lane in lanes))
        return Climbs(lanes)

    def _lane(self, fields: LayoutFields) -> ClimbLane:
        return ClimbLane(
            fields.text(LAYOUT_NAME_KEY),
            fields.number(LAYOUT_ANGLE_DEGREES_KEY),
            self._faces(fields),
            fields.number_strictly_between(LAYOUT_GRADE_KEY, 0.0, MAX_CLIMB_GRADE),
            fields.positive_number(LAYOUT_WIDTH_KEY),
            fields.positive_number(LAYOUT_BLEND_KEY),
            fields.non_negative_number(LAYOUT_RUN_OUT_KEY),
            fields.non_negative_number(LAYOUT_RUN_IN_KEY),
            fields.text(LAYOUT_SURFACE_KEY),
            fields.optional_non_negative_number(LAYOUT_FOOT_RADIUS_KEY, 0.0),
            fields.optional_non_negative_number(LAYOUT_CREST_RADIUS_KEY, 0.0),
            fields.positive_number(LAYOUT_BANK_SLOPE_KEY) if fields.has(LAYOUT_BANK_SLOPE_KEY) else None,
        )

    @staticmethod
    def _faces(fields: LayoutFields) -> tuple[LaneFace, ...]:
        sections = fields.sections(LAYOUT_FACES_KEY)
        if not sections:
            raise LayoutFormatError(fields.child_path(LAYOUT_FACES_KEY), "needs at least 1 face")
        names = tuple(section.choice(LAYOUT_FACE_KEY, tuple(LAYOUT_FACE_NAMES)) for section in sections)
        fields.check_unique(LAYOUT_FACES_KEY, names)
        faces = (
            LaneFace(LAYOUT_FACE_NAMES[name], section.number(LAYOUT_FOOT_OFFSET_KEY))
            for name, section in zip(names, sections)
        )
        return tuple(sorted(faces, key=lambda face: face.face))


class ClimbsWriter:
    def write(self, climbs: Climbs) -> dict[str, Any]:
        return {LAYOUT_LANES_KEY: [self._lane(lane) for lane in climbs.lanes]}

    @staticmethod
    def _face(face: LaneFace) -> dict[str, Any]:
        return {
            LAYOUT_FACE_KEY: next(name for name, index in LAYOUT_FACE_NAMES.items() if index == face.face),
            LAYOUT_FOOT_OFFSET_KEY: face.foot_offset,
        }

    def _lane(self, lane: ClimbLane) -> dict[str, Any]:
        values: dict[str, Any] = {
            LAYOUT_NAME_KEY: lane.name,
            LAYOUT_ANGLE_DEGREES_KEY: lane.angle_degrees,
            LAYOUT_FACES_KEY: [self._face(face) for face in lane.faces],
            LAYOUT_GRADE_KEY: lane.grade,
            LAYOUT_WIDTH_KEY: lane.width,
            LAYOUT_BLEND_KEY: lane.blend,
            LAYOUT_RUN_OUT_KEY: lane.run_out,
            LAYOUT_RUN_IN_KEY: lane.run_in,
            LAYOUT_SURFACE_KEY: lane.surface,
        }
        if lane.foot_radius > 0.0:
            values[LAYOUT_FOOT_RADIUS_KEY] = lane.foot_radius
        if lane.crest_radius > 0.0:
            values[LAYOUT_CREST_RADIUS_KEY] = lane.crest_radius
        if lane.bank_slope is not None:
            values[LAYOUT_BANK_SLOPE_KEY] = lane.bank_slope
        return values
