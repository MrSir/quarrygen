import numpy as np

from quarrygen.constants import LAYOUT_ENTRANCE_ROAD_KEY
from quarrygen.services.layout.quarry_layout import Roads
from quarrygen.services.roads.road import FollowTerrain, HeightSource, Road
from quarrygen.services.roads.road_paths import RoadPaths


class EntranceRoadBuilder:
    def __init__(self, roads: Roads, terrain: HeightSource, paths: RoadPaths) -> None:
        self._roads = roads
        self._terrain = terrain
        self._paths = paths

    def build(self, rim_road: Road) -> Road:
        points = np.asarray(self._roads.entrance_road.points, dtype=np.float64)
        junction = rim_road.point_at(rim_road.nearest_station(points[-1]))
        return Road(
            LAYOUT_ENTRANCE_ROAD_KEY,
            self._roads.surfaces.road,
            self._paths.polyline(np.vstack([points, junction[np.newaxis, :]])),
            self._roads.entrance_road.width,
            FollowTerrain(self._terrain, self._roads.smoothing_length, closed=False),
        )
