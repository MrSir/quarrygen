from pathlib import Path

import pytest

from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry
from quarrygen.services.climbs.climb_lanes import climb_lanes
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import quarry_heights
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.profile.pit_height_field import PitHeightField, pit_height_field
from quarrygen.services.roads.road_network import RoadNetwork, road_network


@pytest.fixture(scope="session")
def build_layout(build_layout_path: Path) -> QuarryLayout:
    return load_layout(build_layout_path)


@pytest.fixture(scope="session")
def build_featured(build_layout: QuarryLayout) -> FeatureResult:
    return quarry_heights(build_layout)


@pytest.fixture(scope="session")
def build_terrain(build_layout: QuarryLayout) -> PitHeightField:
    return pit_height_field(build_layout)


@pytest.fixture(scope="session")
def build_network(build_layout: QuarryLayout) -> RoadNetwork:
    return road_network(build_layout)


@pytest.fixture(scope="session")
def build_lanes(build_layout: QuarryLayout) -> dict[str, ClimbLaneGeometry]:
    return {lane.lane.name: lane for lane in climb_lanes(build_layout)}
