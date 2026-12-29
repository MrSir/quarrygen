import numpy as np

from quarrygen.constants import (
    BANK_AREA_MIN_RISE,
    BANK_AREA_SUFFIX,
    CLIMB_LANE_SAMPLE_SPACING,
    GEOMETRY_EPSILON,
    LAYOUT_CLIMBS_KEY,
    LAYOUT_ROOT_NAME,
    LINE_SEARCH_ITERATIONS,
    NORMAL_LINE_REACH,
    TERRACE_FACE_COORDINATES,
    UPPER_FACE_INDEX,
)
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry, LaneLine, LaneProfile
from quarrygen.services.climbs.lane_section import LaneSection, curve_tangent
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
        stations = self.stations()
        coordinates = self.coordinates(line)
        sections = tuple(self.section(lane, line, stations, coordinates, face) for face in lane.faces)
        self.check_order(lane, sections)
        return ClimbLaneGeometry(lane, line, sections)

    def stations(self) -> FloatArray:
        return np.arange(-NORMAL_LINE_REACH, NORMAL_LINE_REACH + self._spacing, self._spacing)

    def coordinates(self, line: LaneLine) -> FloatArray:
        return np.maximum.accumulate(self._terrain.terrace_coordinate(line.points(self.stations())))

    def line(self, angle_degrees: float) -> LaneLine:
        index = np.array([self._lines.index_at_angle(angle_degrees, self._terrain.pit_centre)], dtype=np.intp)
        origin = self._lines.points(index, np.zeros(1))[0]
        return LaneLine(origin, self._lines.points(index, np.ones(1))[0] - origin)

    def section(
        self, lane: ClimbLane, line: LaneLine, stations: FloatArray, coordinates: FloatArray, face: LaneFace
    ) -> LaneSection:
        top_coordinate, toe_coordinate = TERRACE_FACE_COORDINATES[face.face]
        bottom_height = self._terrain.face_bottom(face.face)
        foot = float(np.interp(toe_coordinate, coordinates, stations)) + face.foot_offset
        edge = float(np.interp(top_coordinate, coordinates, stations))
        top_height = self.height(line, edge)
        if lane.crest_radius > 0.0 and face.face == UPPER_FACE_INDEX:
            top_height = self.crest_height(lane, line, (edge, foot), bottom_height)
        top = foot - (top_height - bottom_height) / lane.grade
        return LaneSection(
            top - curve_tangent(lane.crest_radius, lane.grade) - lane.run_out,
            top,
            foot,
            top_height,
            bottom_height,
            lane.grade,
            lane.foot_radius,
            lane.crest_radius,
            lane.name,
        )

    def height(self, line: LaneLine, station: float) -> float:
        return float(self._terrain.evaluate(line.points(np.array([station])))[0])

    def crest_height(self, lane: ClimbLane, line: LaneLine, ends: tuple[float, float], bottom_height: float) -> float:
        edge, foot = ends
        crest_foot = foot - curve_tangent(lane.crest_radius, lane.grade)
        stations = np.append(np.arange(edge, -NORMAL_LINE_REACH, -self._spacing), -NORMAL_LINE_REACH)
        rises = self._terrain.evaluate(line.points(stations)) - self._crest_heights(
            lane, crest_foot, bottom_height, stations
        )
        reached = np.flatnonzero(rises <= 0.0)
        if len(reached) == 0:
            raise ValueError(
                f"{lane.name}: at grade {lane.grade} the crest doesn't reach the ground within {NORMAL_LINE_REACH} m "
                f"of the outline; use a steeper grade or a smaller foot offset"
            )
        first = int(reached[0])
        if first == 0:
            return self.height(line, edge)
        above, below = float(stations[first]), float(stations[first - 1])
        for _ in range(LINE_SEARCH_ITERATIONS):
            middle = (above + below) / 2.0
            lane_height = float(self._crest_heights(lane, crest_foot, bottom_height, np.asarray(middle)))
            if self.height(line, middle) <= lane_height:
                above = middle
                continue
            below = middle
        return self.height(line, above)

    @staticmethod
    def _crest_heights(lane: ClimbLane, crest_foot: float, bottom_height: float, stations: FloatArray) -> FloatArray:
        return np.asarray(bottom_height + lane.grade * (crest_foot - stations), dtype=np.float64)

    @staticmethod
    def check_order(lane: ClimbLane, sections: tuple[LaneSection, ...]) -> None:
        for upper, lower in zip(sections, sections[1:]):
            if upper.foot_end() > lower.crest_start():
                raise ValueError(
                    f"{lane.name}: the upper slope ends {upper.foot_end() - lower.crest_start():.1f} m past the start "
                    f"of the lower one; use smaller radii or a wider shelf"
                )


class ClimbLaneFeature:
    def __init__(self, geometry: ClimbLaneGeometry, road_distances: FloatArray, windows: GridWindows) -> None:
        self._geometry = geometry
        self._road_distances = road_distances
        self._windows = windows

    def apply(self, heights: FloatArray) -> FeatureResult:
        lane = self._geometry.lane
        reach = lane.width / 2.0 + max(lane.blend, self._geometry.bank_reach(heights))
        window = self._windows.around(self._geometry.centreline(lane.blend), reach)
        terrain = heights[window.rows, window.columns]
        profile = self._geometry.profile(window.points)
        weights = profile.weights * self.lane_factors(self._road_distances[window.rows, window.columns], profile)
        blended = np.asarray(terrain + (profile.heights - terrain) * weights, dtype=np.float64)
        core = self._geometry.footprint(window.points, 0.0)
        area = window_area(lane.name, lane.surface, heights.shape, window, core)
        if lane.bank_slope is None:
            return FeatureResult(replace_window(heights, window, blended), (area,))
        banked = np.maximum(blended, self._geometry.bank_heights(window.points, lane.bank_slope))
        raised = np.asarray((banked - terrain > BANK_AREA_MIN_RISE) & ~core, dtype=np.bool_)
        return FeatureResult(
            replace_window(heights, window, banked),
            (area, window_area(lane.name + BANK_AREA_SUFFIX, lane.surface, heights.shape, window, raised)),
        )

    def lane_factors(self, road_distances: FloatArray, profile: LaneProfile) -> FloatArray:
        factors = self.road_factors(road_distances, profile.slope_distances)
        return np.asarray(np.where(profile.on_curve, 1.0, factors), dtype=np.float64)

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
