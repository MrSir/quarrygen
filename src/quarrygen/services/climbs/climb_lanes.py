import numpy as np

from quarrygen.constants import (
    CLIMB_LANE_SAMPLE_SPACING,
    GEOMETRY_EPSILON,
    LAYOUT_CLIMBS_KEY,
    LAYOUT_ROOT_NAME,
    NORMAL_LINE_REACH,
    TERRACE_FACE_COORDINATES,
)
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry, LaneLine, LaneSection
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import ClimbLane, Climbs, LaneFace, QuarryLayout
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import PitHeightField, pit_height_field
from quarrygen.services.roads.normal_lines import NormalLines
from quarrygen.services.roads.road_carver import GridWindows


class ClimbLaneSurveyor:
    def __init__(self, terrain: PitHeightField, lines: NormalLines, spacing: float = CLIMB_LANE_SAMPLE_SPACING) -> None:
        self._terrain = terrain
        self._lines = lines
        self._spacing = spacing

    def survey(self, lane: ClimbLane) -> ClimbLaneGeometry:
        line = self.line(lane.angle_degrees)
        stations = np.arange(-NORMAL_LINE_REACH, NORMAL_LINE_REACH + self._spacing, self._spacing)
        coordinates = np.maximum.accumulate(self._terrain.terrace_coordinate(line.points(stations)))
        return ClimbLaneGeometry(
            lane, line, tuple(self.section(lane, line, stations, coordinates, face) for face in lane.faces)
        )

    def line(self, angle_degrees: float) -> LaneLine:
        index = np.array([self._lines.index_at_angle(angle_degrees, self._terrain.pit_centre)], dtype=np.intp)
        origin = self._lines.points(index, np.zeros(1))[0]
        return LaneLine(origin, self._lines.points(index, np.ones(1))[0] - origin)

    def section(
        self, lane: ClimbLane, line: LaneLine, stations: FloatArray, coordinates: FloatArray, face: LaneFace
    ) -> LaneSection:
        top_coordinate, toe_coordinate = TERRACE_FACE_COORDINATES[face.face]
        top_height = float(
            self._terrain.evaluate(line.points(np.array([np.interp(top_coordinate, coordinates, stations)])))[0]
        )
        bottom_height = self._terrain.face_bottom(face.face)
        foot = float(np.interp(toe_coordinate, coordinates, stations)) + face.foot_offset
        top = foot - (top_height - bottom_height) / lane.grade
        return LaneSection(top - lane.run_out, top, foot, top_height, bottom_height, lane.grade)


class ClimbLaneFeature:
    def __init__(self, geometry: ClimbLaneGeometry, road_distances: FloatArray, windows: GridWindows) -> None:
        self._geometry = geometry
        self._road_distances = road_distances
        self._windows = windows

    def apply(self, heights: FloatArray) -> FeatureResult:
        lane = self._geometry.lane
        window = self._windows.around(self._geometry.centreline(lane.blend), lane.width / 2.0 + lane.blend)
        terrain = heights[window.rows, window.columns]
        profile = self._geometry.profile(window.points)
        weights = profile.weights * self.road_factors(
            self._road_distances[window.rows, window.columns], profile.slope_distances
        )
        return FeatureResult(
            replace_window(heights, window, terrain + (profile.heights - terrain) * weights),
            (
                window_area(
                    lane.name, lane.surface, heights.shape, window, self._geometry.footprint(window.points, 0.0)
                ),
            ),
        )

    def road_factors(self, road_distances: FloatArray, slope_distances: FloatArray) -> FloatArray:
        taper = np.maximum(np.minimum(self._geometry.lane.blend, road_distances + slope_distances), GEOMETRY_EPSILON)
        return np.asarray(1.0 - cosine_falloff(road_distances / taper), dtype=np.float64)

    def gap_mask(self, shape: tuple[int, ...]) -> BoolArray:
        lane = self._geometry.lane
        window = self._windows.around(self._geometry.centreline(lane.blend), lane.width / 2.0 + lane.blend)
        mask = np.zeros(shape, dtype=np.bool_)
        mask[window.rows, window.columns] = self._geometry.footprint(window.points, lane.blend)
        return mask


def climb_lanes(layout: QuarryLayout) -> tuple[ClimbLaneGeometry, ...]:
    surveyor = ClimbLaneSurveyor(pit_height_field(layout), NormalLines(sample_outline(layout.outline)))
    return tuple(surveyor.survey(lane) for lane in _climbs(layout).lanes)


def _climbs(layout: QuarryLayout) -> Climbs:
    if layout.climbs is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_CLIMBS_KEY}", "missing")
    return layout.climbs
