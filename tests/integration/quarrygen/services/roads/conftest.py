from pathlib import Path

import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.layout.quarry_layout import QuarryLayout, Roads
from quarrygen.services.profile.pit_height_field import PitHeightField, heights, pit_height_field
from quarrygen.services.roads.road import Road
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import RoadNetwork, heights_with_roads, road_areas, road_network
from tests.road_survey import RoadSurvey


@pytest.fixture(scope="session")
def roads_layout(roads_layout_path: Path) -> QuarryLayout:
    return load_layout(roads_layout_path)


@pytest.fixture(scope="session")
def roads_section(roads_layout: QuarryLayout) -> Roads:
    assert roads_layout.roads is not None
    return roads_layout.roads


@pytest.fixture(scope="session")
def roads_field(roads_layout: QuarryLayout) -> PitHeightField:
    return pit_height_field(roads_layout)


@pytest.fixture(scope="session")
def network(roads_layout: QuarryLayout) -> RoadNetwork:
    return road_network(roads_layout)


@pytest.fixture(scope="session")
def roads_by_name(network: RoadNetwork) -> dict[str, Road]:
    return {road.name: road for road in network.carve_order()}


@pytest.fixture(scope="session")
def bare_heights(roads_layout: QuarryLayout) -> FloatArray:
    return heights(roads_layout)


@pytest.fixture(scope="session")
def carved_heights(roads_layout: QuarryLayout) -> FloatArray:
    return heights_with_roads(roads_layout)


@pytest.fixture(scope="session")
def surface_areas(network: RoadNetwork, bare_heights: FloatArray) -> tuple[SurfaceArea, ...]:
    return road_areas(network, bare_heights.shape)


@pytest.fixture(scope="session")
def footprints(surface_areas: tuple[SurfaceArea, ...]) -> dict[str, BoolArray]:
    return {area.name: area.mask for area in surface_areas}


@pytest.fixture(scope="session")
def survey(carved_heights: FloatArray, bare_heights: FloatArray, footprints: dict[str, BoolArray]) -> RoadSurvey:
    return RoadSurvey(carved_heights, bare_heights, footprints, HEIGHT_GRID_SPACING)
