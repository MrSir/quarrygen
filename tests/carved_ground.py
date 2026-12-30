from dataclasses import dataclass
from functools import cached_property

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import apply
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.profile.pit_height_field import pit_height_field
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import RoadNetwork, heights_with_roads, road_areas, road_network


@dataclass(frozen=True, eq=False)
class CarvedGround:
    layout: QuarryLayout
    network: RoadNetwork
    heights: FloatArray
    roads: tuple[SurfaceArea, ...]

    def featured(self, layout: QuarryLayout) -> FeatureResult:
        return apply(self.heights, layout, self.roads, HEIGHT_GRID_SPACING, self.network)

    @cached_property
    def terrace_coordinates(self) -> FloatArray:
        size = self.layout.map_size
        return pit_height_field(self.layout).terrace_coordinate(
            vertex_grid(size.width, size.depth, HEIGHT_GRID_SPACING)
        )


def carved_ground(layout: QuarryLayout) -> CarvedGround:
    network = road_network(layout)
    heights = heights_with_roads(layout, HEIGHT_GRID_SPACING, network)
    heights.flags.writeable = False
    return CarvedGround(layout, network, heights, road_areas(network, heights.shape))
