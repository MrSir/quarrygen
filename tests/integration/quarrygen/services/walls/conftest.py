import dataclasses

import pytest

from quarrygen.services.build.quarry_build import QuarryBuilder, TerrainResult, quarry_builder
from quarrygen.services.layout.quarry_layout import QuarryLayout, RampBench
from quarrygen.services.walls.quarry_walls import QuarryWallBuilder
from quarrygen.services.walls.wall_section import WallSection
from tests.constants.roads import RAMP_BENCH
from tests.constants.walls import BENCHED_FACE_ROUNDING, BENCHED_FACE_SLOPE, BENCHED_SECTION_LENGTH
from tests.wall_support import quarry_walls


@pytest.fixture(scope="session")
def benched_layout(build_layout: QuarryLayout) -> QuarryLayout:
    assert build_layout.roads is not None
    assert build_layout.terrace is not None
    shoulder = dataclasses.replace(build_layout.roads.shoulder, cut_slope=BENCHED_FACE_SLOPE)
    return dataclasses.replace(
        build_layout,
        roads=dataclasses.replace(build_layout.roads, ramp_bench=RampBench(*RAMP_BENCH), shoulder=shoulder),
        terrace=dataclasses.replace(
            build_layout.terrace, face_slope=BENCHED_FACE_SLOPE, face_rounding=BENCHED_FACE_ROUNDING
        ),
        walls=quarry_walls(section_length=BENCHED_SECTION_LENGTH),
    )


@pytest.fixture(scope="session")
def benched_builder(benched_layout: QuarryLayout) -> QuarryBuilder:
    return quarry_builder(benched_layout)


@pytest.fixture(scope="session")
def benched_terrain(benched_builder: QuarryBuilder) -> TerrainResult:
    return benched_builder.terrain()


@pytest.fixture(scope="session")
def wall_builder(benched_builder: QuarryBuilder, benched_terrain: TerrainResult) -> QuarryWallBuilder:
    return benched_builder.wall_builder(benched_terrain)


@pytest.fixture(scope="session")
def benched_sections(wall_builder: QuarryWallBuilder) -> tuple[WallSection, ...]:
    return tuple(wall_builder.sections())
