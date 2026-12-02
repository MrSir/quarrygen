from pathlib import Path

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from tests.constants import (
    CIRCLE_CENTRE,
    CIRCLE_LAYOUT_FILE,
    CIRCLE_RADIUS,
    DENSE_CIRCLE_VERTEX_COUNT,
    FIXTURES_FOLDER,
    ROADS_LAYOUT_FILE,
    ROUNDED_RECTANGLE_LAYOUT_FILE,
    TERRACED_CIRCLE_LAYOUT_FILE,
)


@pytest.fixture(scope="session")
def fixtures_folder() -> Path:
    return Path(__file__).resolve().parent / FIXTURES_FOLDER


@pytest.fixture(scope="session")
def circle_layout_path(fixtures_folder: Path) -> Path:
    return fixtures_folder / CIRCLE_LAYOUT_FILE


@pytest.fixture(scope="session")
def rounded_rectangle_layout_path(fixtures_folder: Path) -> Path:
    return fixtures_folder / ROUNDED_RECTANGLE_LAYOUT_FILE


@pytest.fixture(scope="session")
def terraced_circle_layout_path(fixtures_folder: Path) -> Path:
    return fixtures_folder / TERRACED_CIRCLE_LAYOUT_FILE


@pytest.fixture(scope="session")
def roads_layout_path(fixtures_folder: Path) -> Path:
    return fixtures_folder / ROADS_LAYOUT_FILE


@pytest.fixture(scope="session")
def dense_circle_polyline() -> FloatArray:
    angles = np.linspace(0.0, 2.0 * np.pi, DENSE_CIRCLE_VERTEX_COUNT + 1)
    angles[-1] = 0.0
    return np.column_stack(
        (CIRCLE_CENTRE[0] + CIRCLE_RADIUS * np.cos(angles), CIRCLE_CENTRE[1] + CIRCLE_RADIUS * np.sin(angles)),
    )
