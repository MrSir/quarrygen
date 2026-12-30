from pathlib import Path

import pytest

from quarrygen.services.build.quarry_build import QuarryBuild, QuarryBuilder, TerrainResult, quarry_builder
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.layout.quarry_layout import QuarryLayout


@pytest.fixture(scope="session")
def build_layout(build_layout_path: Path) -> QuarryLayout:
    return load_layout(build_layout_path)


@pytest.fixture(scope="session")
def build_builder(build_layout: QuarryLayout) -> QuarryBuilder:
    return quarry_builder(build_layout)


@pytest.fixture(scope="session")
def build_terrain_result(build_builder: QuarryBuilder) -> TerrainResult:
    result = build_builder.terrain()
    result.featured.heights.flags.writeable = False
    return result


@pytest.fixture(scope="session")
def quarry_build(build_builder: QuarryBuilder, build_terrain_result: TerrainResult) -> QuarryBuild:
    return build_builder.build_on(build_terrain_result)
