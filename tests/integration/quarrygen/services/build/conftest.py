import numpy as np
import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.build.quarry_build import QuarryBuild, build
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.outline.signed_distance import SignedDistanceField
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import RoadNetwork, road_areas


@pytest.fixture(scope="session")
def quarry_build(build_layout: QuarryLayout) -> QuarryBuild:
    return build(build_layout)


@pytest.fixture(scope="session")
def build_sampler(quarry_build: QuarryBuild) -> GridSampler:
    return GridSampler(quarry_build.heights, quarry_build.spacing)


@pytest.fixture(scope="session")
def build_grid(build_layout: QuarryLayout) -> FloatArray:
    return vertex_grid(build_layout.map_size.width, build_layout.map_size.depth, HEIGHT_GRID_SPACING)


@pytest.fixture(scope="session")
def build_signed_distances(build_layout: QuarryLayout, build_grid: FloatArray) -> FloatArray:
    return np.asarray(SignedDistanceField(sample_outline(build_layout.outline)).evaluate(build_grid), dtype=np.float64)


@pytest.fixture(scope="session")
def build_road_areas(build_network: RoadNetwork, quarry_build: QuarryBuild) -> tuple[SurfaceArea, ...]:
    return road_areas(build_network, quarry_build.heights.shape, quarry_build.spacing)


@pytest.fixture(scope="session")
def build_road_mask(build_road_areas: tuple[SurfaceArea, ...]) -> BoolArray:
    return np.asarray(np.any([area.mask for area in build_road_areas], axis=0), dtype=np.bool_)
