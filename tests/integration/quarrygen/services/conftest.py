import pytest

from quarrygen.services.build.quarry_build import TerrainResult
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.profile.pit_height_field import PitHeightField, pit_height_field
from quarrygen.services.roads.road_network import RoadNetwork


@pytest.fixture(scope="session")
def build_featured(build_terrain_result: TerrainResult) -> FeatureResult:
    featured = build_terrain_result.featured
    return FeatureResult(featured.heights, build_terrain_result.roads + featured.areas, featured.garden_level)


@pytest.fixture(scope="session")
def build_terrain(build_layout: QuarryLayout) -> PitHeightField:
    return pit_height_field(build_layout)


@pytest.fixture(scope="session")
def build_network(build_terrain_result: TerrainResult) -> RoadNetwork:
    return build_terrain_result.network


@pytest.fixture(scope="session")
def build_lanes(build_terrain_result: TerrainResult) -> dict[str, ClimbLaneGeometry]:
    return {lane.lane.name: lane for lane in build_terrain_result.lanes}
