import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from tests.constants import UNIT_SQUARE_ORIGIN, UNIT_SQUARE_SIDE


@pytest.fixture
def square_points() -> FloatArray:
    corners = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    return np.asarray(UNIT_SQUARE_ORIGIN) + UNIT_SQUARE_SIDE * corners


@pytest.fixture
def square_polyline(square_points: FloatArray) -> FloatArray:
    return np.vstack([square_points, square_points[:1]])
