from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    LAYOUT_RIM_ROAD_KEY,
    LAYOUT_SHELF_LOOP_KEY,
    NORMAL_LINE_REACH,
    TERRACE_SHELF_CENTRE_COORDINATE,
)
from quarrygen.services.geometry.angle_spot import angle_spot_weight
from quarrygen.services.geometry.arrays import FloatArray, IndexArray
from quarrygen.services.geometry.polygon import polar_angles
from quarrygen.services.layout.quarry_layout import Roads
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.road import FixedGrade, FollowTerrain, Road
from quarrygen.services.roads.road_paths import RoadPaths


@dataclass(frozen=True, eq=False)
class RingRoad:
    road: Road
    offsets: FloatArray


class RingRoadBuilder:
    def __init__(
        self,
        roads: Roads,
        terrain: PitHeightField,
        lines: NormalLines,
        search: NormalLineSearch,
        paths: RoadPaths,
    ) -> None:
        self._roads = roads
        self._terrain = terrain
        self._lines = lines
        self._search = search
        self._paths = paths

    def rim_road(self) -> RingRoad:
        offsets = np.full(self._lines.count, -self._roads.rim_road.offset)
        road = Road(
            LAYOUT_RIM_ROAD_KEY,
            self._roads.surfaces.road,
            self._paths.ring(offsets),
            self._roads.rim_road.width,
            FollowTerrain(self._terrain, self._roads.smoothing_length, closed=True),
        )
        return RingRoad(road, offsets)

    def shelf_loop(self, shelf_height: float) -> RingRoad:
        indices = np.arange(self._lines.count)
        offsets = self._search.solve(
            lambda points: self._terrain.terrace_coordinate(points) - TERRACE_SHELF_CENTRE_COORDINATE,
            indices,
            np.full(self._lines.count, -NORMAL_LINE_REACH),
            np.full(self._lines.count, NORMAL_LINE_REACH),
        )
        offsets = offsets + self._shelf_loop_shifts(indices)
        road = Road(
            LAYOUT_SHELF_LOOP_KEY,
            self._roads.surfaces.road,
            self._paths.ring(offsets),
            self._roads.shelf_loop.width,
            FixedGrade(shelf_height, shelf_height),
            self._roads.shelf_loop.fill_slope,
        )
        return RingRoad(road, offsets)

    def _shelf_loop_shifts(self, indices: IndexArray) -> FloatArray:
        loop = self._roads.shelf_loop
        angles = polar_angles(self._lines.points(indices, np.zeros(len(indices))), self._terrain.pit_centre)
        shifts = np.full(len(indices), loop.offset)
        for detour in loop.detours:
            shifts += detour.offset * angle_spot_weight(angles, detour.angle_degrees, detour.spread_degrees)
        return shifts
