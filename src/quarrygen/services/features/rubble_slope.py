from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    BANK_AREA_MIN_RISE,
    BANK_AREA_SUFFIX,
    LANDSCAPE_MAX_FACE_SLOPE,
    TERRACE_FACE_COORDINATES,
)
from quarrygen.services.climbs.climb_lane import LaneLine
from quarrygen.services.climbs.climb_lanes import ClimbLaneSurveyor
from quarrygen.services.climbs.lane_section import LaneSection, curve_tangent
from quarrygen.services.features.feature import FeatureResult, replace_window, window_area
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.relief import relief
from quarrygen.services.layout.quarry_layout import RubbleSlope
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.road_carver import GridWindow, GridWindows


@dataclass(frozen=True, eq=False)
class RubbleSlopeGeometry:
    slope: RubbleSlope
    line: LaneLine
    section: LaneSection

    def berm_start(self) -> float:
        return self.section.crest_start() - self.slope.berm_width

    def centreline(self) -> FloatArray:
        return self.line.points(np.array([self.berm_start(), self.section.foot_end()]))

    def lateral_excess(self, points: FloatArray) -> FloatArray:
        return np.asarray(np.maximum(self.line.laterals(points) - self.slope.width / 2.0, 0.0), dtype=np.float64)

    def footprint(self, points: FloatArray) -> BoolArray:
        stations = self.line.stations(points)
        along = (stations >= self.berm_start()) & (stations <= self.section.foot_end())
        return np.asarray(along & (self.lateral_excess(points) <= 0.0), dtype=np.bool_)

    def surface(self, points: FloatArray, terrain: FloatArray) -> FloatArray:
        stations = self.line.stations(points)
        laterals = self.lateral_excess(points)
        plane = self.section.heights(stations)
        bank = self.slope.bank_slope
        steepest = max(bank, LANDSCAPE_MAX_FACE_SLOPE)
        fill = self.section.spreads(stations, laterals, bank, bank, steepest)
        cut = self.section.spreads(stations, laterals, bank, steepest, bank)
        return np.asarray(np.clip(terrain, plane - fill, plane + cut), dtype=np.float64)

    def bank_reach(self, heights: FloatArray) -> float:
        return relief(heights, self.section.levels()) / self.slope.bank_slope

    def berm(self, points: FloatArray) -> FloatArray:
        half_width = self.slope.berm_width / 2.0
        offsets = np.abs(self.line.stations(points) - self.berm_start() - half_width)
        along = cosine_falloff(offsets / half_width)
        return np.asarray(
            self.slope.berm_height * along * cosine_falloff(self.lateral_excess(points) / half_width), dtype=np.float64
        )


class RubbleSlopeSurveyor:
    def __init__(self, terrain: PitHeightField, fall_lines: ClimbLaneSurveyor) -> None:
        self._terrain = terrain
        self._fall_lines = fall_lines

    def survey(self, slope: RubbleSlope) -> RubbleSlopeGeometry:
        line = self._fall_lines.line(slope.angle_degrees)
        edge = np.interp(
            TERRACE_FACE_COORDINATES[slope.face][0], self._fall_lines.coordinates(line), self._fall_lines.stations()
        )
        return RubbleSlopeGeometry(slope, line, self.section(slope, line, float(edge) + slope.edge_offset))

    def section(self, slope: RubbleSlope, line: LaneLine, top: float) -> LaneSection:
        crest_start = top - curve_tangent(slope.crest_radius, slope.slope)
        top_height = float(self._terrain.evaluate(line.points(np.array([crest_start])))[0])
        bottom_height = self._terrain.face_bottom(slope.face)
        return LaneSection(
            crest_start,
            top,
            top + (top_height - bottom_height) / slope.slope,
            top_height,
            bottom_height,
            slope.slope,
            slope.foot_radius,
            slope.crest_radius,
            slope.name,
        )


class RubbleSlopeFeature:
    def __init__(self, geometry: RubbleSlopeGeometry, windows: GridWindows) -> None:
        self._geometry = geometry
        self._windows = windows

    def apply(self, heights: FloatArray) -> FeatureResult:
        window = self.window(max(self._geometry.bank_reach(heights), self._geometry.slope.berm_width / 2.0))
        terrain = heights[window.rows, window.columns]
        surface = self._geometry.surface(window.points, terrain)
        core = self._geometry.footprint(window.points)
        slope = self._geometry.slope
        return FeatureResult(
            replace_window(heights, window, surface + self._geometry.berm(window.points)),
            (
                window_area(slope.name, slope.surface, heights.shape, window, core),
                window_area(
                    slope.name + BANK_AREA_SUFFIX,
                    slope.surface,
                    heights.shape,
                    window,
                    np.asarray((np.abs(surface - terrain) > BANK_AREA_MIN_RISE) & ~core, dtype=np.bool_),
                ),
            ),
        )

    def window(self, bank_reach: float) -> GridWindow:
        return self._windows.around(self._geometry.centreline(), self._geometry.slope.width / 2.0 + bank_reach)

    def gap_mask(self, shape: tuple[int, ...]) -> BoolArray:
        window = self.window(0.0)
        mask = np.zeros(shape, dtype=np.bool_)
        mask[window.rows, window.columns] = self._geometry.footprint(window.points)
        return mask
