from typing import Any

import numpy as np
import pytest

from quarrygen.constants import LAYOUT_FORMAT_VERSION
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import (
    EdgeNoise,
    EntranceRoad,
    Hillside,
    MapSize,
    NoiseLayer,
    PlayableBounds,
    QuarryLayout,
    Ramp,
    RimRoad,
    Roads,
    RoadSurfaces,
    ShelfLoop,
    ShelfWidth,
    Shoulder,
    Terrace,
    WideSpot,
)
from tests.constants.layout import UNIT_SQUARE_BOUNDS, UNIT_SQUARE_MAP_SIZE, UNIT_SQUARE_ORIGIN, UNIT_SQUARE_SIDE
from tests.constants.roads import (
    ENTRANCE_RAMP,
    ENTRANCE_ROAD_POINTS,
    ENTRANCE_ROAD_WIDTH,
    FLOOR_RAMP,
    RIM_ROAD,
    ROAD_CROSSFALL,
    ROAD_LINK_LENGTH,
    ROAD_SHOULDER,
    ROAD_SMOOTHING_LENGTH,
    ROAD_SURFACES,
    SHELF_LOOP_WIDTH,
)
from tests.constants.terrain import (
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
        "format_version": LAYOUT_FORMAT_VERSION,
        "map": {"size": list(UNIT_SQUARE_MAP_SIZE)},
        "outline": {"points": [[100.0, 100.0], [900.0, 100.0], [900.0, 900.0], [100.0, 900.0]]},
    }


@pytest.fixture
def playable_bounds() -> PlayableBounds:
    return PlayableBounds(*UNIT_SQUARE_BOUNDS)


@pytest.fixture
def quarry_layout() -> QuarryLayout:
    return QuarryLayout(
        MapSize(*UNIT_SQUARE_MAP_SIZE),
        ((100.0, 100.0), (900.0, 100.0), (900.0, 900.0), (100.0, 900.0)),
    )


def ramp_data(ramp: tuple[float, float, float, bool, float]) -> dict[str, Any]:
    width, grade, start_angle_degrees, clockwise, face_offset = ramp
    return {
        "width": width,
        "grade": grade,
        "start_angle_degrees": start_angle_degrees,
        "direction": "clockwise" if clockwise else "counterclockwise",
        "face_offset": face_offset,
    }


@pytest.fixture
def roads_data() -> dict[str, Any]:
    return {
        "surfaces": {"road": ROAD_SURFACES[0], "ramp": ROAD_SURFACES[1]},
        "crossfall": ROAD_CROSSFALL,
        "shoulder": {"width": ROAD_SHOULDER[0], "slope": ROAD_SHOULDER[1]},
        "smoothing_length": ROAD_SMOOTHING_LENGTH,
        "link_length": ROAD_LINK_LENGTH,
        "rim_road": {"width": RIM_ROAD[0], "offset": RIM_ROAD[1]},
        "entrance_road": {"width": ENTRANCE_ROAD_WIDTH, "points": [list(point) for point in ENTRANCE_ROAD_POINTS]},
        "shelf_loop": {"width": SHELF_LOOP_WIDTH},
        "entrance_ramp": ramp_data(ENTRANCE_RAMP),
        "floor_ramp": ramp_data(FLOOR_RAMP),
    }


@pytest.fixture
def roads() -> Roads:
    return Roads(
        RoadSurfaces(*ROAD_SURFACES),
        ROAD_CROSSFALL,
        Shoulder(*ROAD_SHOULDER),
        ROAD_SMOOTHING_LENGTH,
        ROAD_LINK_LENGTH,
        RimRoad(*RIM_ROAD),
        EntranceRoad(ENTRANCE_ROAD_WIDTH, ENTRANCE_ROAD_POINTS),
        ShelfLoop(SHELF_LOOP_WIDTH),
        Ramp(*ENTRANCE_RAMP),
        Ramp(*FLOOR_RAMP),
    )
