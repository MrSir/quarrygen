from pathlib import Path

import pytest

from quarrygen.services.build.quarry_build import QuarryBuild, QuarryBuilder, TerrainResult, quarry_builder
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.layout.quarry_layout import QuarryLayout
from tests.outline_spy import recorded_outline_distances


@pytest.fixture(scope="session")
def build_layout(build_layout_path: Path) -> QuarryLayout:
    return load_layout(build_layout_path)


@pytest.fixture(scope="session")
def build_distance_point_counts() -> list[int]:
    return []


@pytest.fixture(scope="session")
def build_builder(build_layout: QuarryLayout, build_distance_point_counts: list[int]) -> QuarryBuilder:
    with recorded_outline_distances(build_distance_point_counts):
        return quarry_builder(build_layout)


@pytest.fixture(scope="session")
def build_terrain_result(build_builder: QuarryBuilder, build_distance_point_counts: list[int]) -> TerrainResult:
    with recorded_outline_distances(build_distance_point_counts):
        result = build_builder.terrain()
    result.featured.heights.flags.writeable = False
    result.outline_distances.flags.writeable = False
    return result


@pytest.fixture(scope="session")
def quarry_build(
    build_builder: QuarryBuilder, build_terrain_result: TerrainResult, build_distance_point_counts: list[int]
) -> QuarryBuild:
    with recorded_outline_distances(build_distance_point_counts):
        return build_builder.build_on(build_terrain_result)
