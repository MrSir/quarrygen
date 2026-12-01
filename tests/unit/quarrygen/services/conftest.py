from typing import Any

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import (
    EdgeNoise,
    Hillside,
    MapSize,
    NoiseLayer,
    QuarryLayout,
    ShelfWidth,
    Terrace,
    WideSpot,
)
from tests.constants import (
    DISTANCE_NOISE,
    FACE_NOISE,
    HILLSIDE_GRADE,
    HILLSIDE_UPHILL_DIRECTION,
    SHELF_MAX_WIDTH,
    SHELF_MIN_WIDTH,
    TERRACE_BENCH_HEIGHTS,
    TERRACE_FACE_ROUNDING,
    TERRACE_FACE_SLOPE,
    TERRACE_FLOOR_HEIGHT,
    UNIT_SQUARE_MAP_SIZE,
    UNIT_SQUARE_ORIGIN,
    UNIT_SQUARE_SIDE,
    WIDE_SPOTS,
)


@pytest.fixture
def square_points() -> FloatArray:
    corners = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    return np.asarray(UNIT_SQUARE_ORIGIN) + UNIT_SQUARE_SIDE * corners


@pytest.fixture
def square_polyline(square_points: FloatArray) -> FloatArray:
    return np.vstack([square_points, square_points[:1]])


@pytest.fixture
def terrace_data() -> dict[str, Any]:
    return {
        "floor_height": TERRACE_FLOOR_HEIGHT,
        "bench_heights": list(TERRACE_BENCH_HEIGHTS),
        "face_slope": TERRACE_FACE_SLOPE,
        "face_rounding": TERRACE_FACE_ROUNDING,
        "shelf_width": {
            "min": SHELF_MIN_WIDTH,
            "max": SHELF_MAX_WIDTH,
            "wide_spots": [{"angle_degrees": angle, "spread_degrees": spread} for angle, spread in WIDE_SPOTS],
        },
    }


@pytest.fixture
def terrace() -> Terrace:
    return Terrace(
        TERRACE_FLOOR_HEIGHT,
        TERRACE_BENCH_HEIGHTS,
        TERRACE_FACE_SLOPE,
        TERRACE_FACE_ROUNDING,
        ShelfWidth(SHELF_MIN_WIDTH, SHELF_MAX_WIDTH, tuple(WideSpot(*spot) for spot in WIDE_SPOTS)),
    )


@pytest.fixture
def hillside_data() -> dict[str, Any]:
    return {"grade": HILLSIDE_GRADE, "uphill_direction": list(HILLSIDE_UPHILL_DIRECTION)}


@pytest.fixture
def hillside() -> Hillside:
    return Hillside(HILLSIDE_GRADE, HILLSIDE_UPHILL_DIRECTION)


@pytest.fixture
def edge_noise_data() -> dict[str, Any]:
    return {
        "distance": dict(zip(("seed", "amplitude", "wavelength"), DISTANCE_NOISE, strict=True)),
        "face": dict(zip(("seed", "amplitude", "wavelength"), FACE_NOISE, strict=True)),
    }


@pytest.fixture
def edge_noise() -> EdgeNoise:
    return EdgeNoise(NoiseLayer(*DISTANCE_NOISE), NoiseLayer(*FACE_NOISE))


@pytest.fixture
def layout_data() -> dict[str, Any]:
    return {
        "format_version": 1,
        "map": {"size": list(UNIT_SQUARE_MAP_SIZE)},
        "outline": {"points": [[100.0, 100.0], [900.0, 100.0], [900.0, 900.0], [100.0, 900.0]]},
    }


@pytest.fixture
def quarry_layout() -> QuarryLayout:
    return QuarryLayout(
        MapSize(*UNIT_SQUARE_MAP_SIZE),
        ((100.0, 100.0), (900.0, 100.0), (900.0, 900.0), (100.0, 900.0)),
    )
