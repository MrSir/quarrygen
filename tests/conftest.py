from pathlib import Path
from typing import Any

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import (
    Features,
    LobeHollow,
    LongSide,
    OuterBerm,
    SafetyBerm,
    ScreeCollapse,
    SpoilHeap,
    SpoilHeaps,
    StartPad,
)
from tests.constants import (
    CIRCLE_CENTRE,
    CIRCLE_LAYOUT_FILE,
    CIRCLE_RADIUS,
    DENSE_CIRCLE_VERTEX_COUNT,
    FEATURE_LOBE_HOLLOW,
    FEATURE_LONG_SIDE,
    FEATURE_NORTH_HEAP,
    FEATURE_OUTER_BERM,
    FEATURE_PICK_UP_HEAP,
    FEATURE_SAFETY_BERM,
    FEATURE_SCREE_COLLAPSE,
    FEATURE_SCREE_FACE_NAME,
    FEATURE_SPOIL_ROUNDING,
    FEATURE_SPOIL_SURFACE,
    FEATURE_START_PAD,
    FEATURES_LAYOUT_FILE,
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
def features_layout_path(fixtures_folder: Path) -> Path:
    return fixtures_folder / FEATURES_LAYOUT_FILE


@pytest.fixture(scope="session")
def dense_circle_polyline() -> FloatArray:
    angles = np.linspace(0.0, 2.0 * np.pi, DENSE_CIRCLE_VERTEX_COUNT + 1)
    angles[-1] = 0.0
    return np.column_stack(
        (CIRCLE_CENTRE[0] + CIRCLE_RADIUS * np.cos(angles), CIRCLE_CENTRE[1] + CIRCLE_RADIUS * np.sin(angles)),
    )


@pytest.fixture
def features() -> Features:
    return Features(
        SafetyBerm(*FEATURE_SAFETY_BERM),
        LobeHollow(*FEATURE_LOBE_HOLLOW),
        ScreeCollapse(*FEATURE_SCREE_COLLAPSE),
        SpoilHeaps(
            FEATURE_SPOIL_SURFACE,
            FEATURE_SPOIL_ROUNDING,
            (SpoilHeap(*FEATURE_PICK_UP_HEAP, LongSide(*FEATURE_LONG_SIDE)), SpoilHeap(*FEATURE_NORTH_HEAP)),
        ),
        StartPad(*FEATURE_START_PAD),
        OuterBerm(*FEATURE_OUTER_BERM),
    )


def heap_data(heap: tuple[str, tuple[float, float], float, float, float]) -> dict[str, Any]:
    name, centre, height, top_radius, slope = heap
    return {"name": name, "centre": list(centre), "height": height, "top_radius": top_radius, "slope": slope}


@pytest.fixture
def features_data() -> dict[str, Any]:
    height, width, max_slope, rim_offset, lip_offset, gap_taper, berm_surface = FEATURE_SAFETY_BERM
    centre, radius, depth, water_radius, mud_width, water, mud = FEATURE_LOBE_HOLLOW
    angle, _, top_width, scree_slope, fan_spread, blend, scree_surface = FEATURE_SCREE_COLLAPSE
    side_angle, spread, side_slope = FEATURE_LONG_SIDE
    pad_centre, pad_radius, pad_blend, pad_surface = FEATURE_START_PAD
    outer_width, curve_length, outer_slope, outer_taper, outer_surface = FEATURE_OUTER_BERM
    pick_up = heap_data(FEATURE_PICK_UP_HEAP)
    pick_up["long_side"] = {"angle_degrees": side_angle, "spread_degrees": spread, "slope": side_slope}
    return {
        "safety_berm": {
            "height": height,
            "width": width,
            "max_slope": max_slope,
            "rim_offset": rim_offset,
            "lip_offset": lip_offset,
            "gap_taper": gap_taper,
            "surface": berm_surface,
        },
        "lobe_hollow": {
            "centre": list(centre),
            "radius": radius,
            "depth": depth,
            "water_radius": water_radius,
            "mud_width": mud_width,
            "surfaces": {"water": water, "mud": mud},
        },
        "scree_collapse": {
            "angle_degrees": angle,
            "face": FEATURE_SCREE_FACE_NAME,
            "top_width": top_width,
            "slope": scree_slope,
            "fan_spread": fan_spread,
            "blend": blend,
            "surface": scree_surface,
        },
        "spoil_heaps": {
            "surface": FEATURE_SPOIL_SURFACE,
            "rounding": FEATURE_SPOIL_ROUNDING,
            "heaps": [pick_up, heap_data(FEATURE_NORTH_HEAP)],
        },
        "start_pad": {"centre": list(pad_centre), "radius": pad_radius, "blend": pad_blend, "surface": pad_surface},
        "outer_berm": {
            "width": outer_width,
            "curve_length": curve_length,
            "slope": outer_slope,
            "gap_taper": outer_taper,
            "surface": outer_surface,
        },
    }
