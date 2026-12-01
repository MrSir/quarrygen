import dataclasses
from pathlib import Path

import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.layout.quarry_layout import EdgeNoise, NoiseLayer, QuarryLayout
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.outline.signed_distance import signed_distance
from quarrygen.services.profile.pit_height_field import heights


@pytest.fixture(scope="session")
def terraced_layout(terraced_circle_layout_path: Path) -> QuarryLayout:
    return load_layout(terraced_circle_layout_path)


@pytest.fixture(scope="session")
def flat_quiet_layout(terraced_layout: QuarryLayout) -> QuarryLayout:
    return dataclasses.replace(terraced_layout, hillside=None, edge_noise=None)


@pytest.fixture(scope="session")
def tilted_quiet_layout(terraced_layout: QuarryLayout) -> QuarryLayout:
    return dataclasses.replace(terraced_layout, edge_noise=None)


@pytest.fixture(scope="session")
def terraced_polyline(terraced_layout: QuarryLayout) -> FloatArray:
    return sample_outline(terraced_layout.outline)


@pytest.fixture(scope="session")
def flat_quiet_heights(flat_quiet_layout: QuarryLayout) -> FloatArray:
    return heights(flat_quiet_layout)


@pytest.fixture(scope="session")
def tilted_quiet_heights(tilted_quiet_layout: QuarryLayout) -> FloatArray:
    return heights(tilted_quiet_layout)


@pytest.fixture(scope="session")
def terraced_heights(terraced_layout: QuarryLayout) -> FloatArray:
    return heights(terraced_layout)


@pytest.fixture(scope="session")
def terraced_distances(terraced_layout: QuarryLayout, terraced_polyline: FloatArray) -> FloatArray:
    grid = vertex_grid(terraced_layout.map_size.width, terraced_layout.map_size.depth, HEIGHT_GRID_SPACING)
    return signed_distance(grid, terraced_polyline)


@pytest.fixture(scope="session")
def without_face_noise_heights(terraced_layout: QuarryLayout) -> FloatArray:
    assert terraced_layout.edge_noise is not None
    silent_face = EdgeNoise(terraced_layout.edge_noise.distance, NoiseLayer.silent())
    return heights(dataclasses.replace(terraced_layout, edge_noise=silent_face))
