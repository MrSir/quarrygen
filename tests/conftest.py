from pathlib import Path
from typing import Any

import numpy as np
import pytest

from quarrygen.constants import LAYOUT_FACE_NAMES
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import (
    AnchorLeg,
    Anchors,
    BenchmarkRoute,
    ClimbLane,
    Climbs,
    Course,
    EntranceAnchors,
    Features,
    Forest,
    LaneFace,
    LobeHollow,
    LongSide,
    NamedPoint,
    OuterBerm,
    PathLeg,
    PickUp,
    SafetyBerm,
    ScreeCollapse,
    SpoilHeap,
    SpoilHeaps,
    StartPad,
    Surfaces,
    SurfaceZones,
    Trail,
    Viewpoint,
)
from tests.constants.build import (
    ANCHOR_COURSE,
    ANCHOR_ENTRANCE,
    ANCHOR_PICK_UP,
    ANCHOR_ROUTE_ANCHORS,
    ANCHOR_ROUTE_PATHS,
    ANCHOR_ROUTE_RIM_TARGET,
    ANCHOR_ROUTE_SPACING,
    ANCHOR_START_MAX_SLOPE,
    BUILD_LAYOUT_FILE,
    BUILD_TERRAIN_FIXTURE,
    FOREST_BAND_WIDTH,
    FOREST_ROAD_CLEARANCE,
    FOREST_TRAIL,
    FOREST_VIEWPOINTS,
    SURFACE_NAMES,
    SURFACE_ZONES,
    VIEWPOINT_FIELDS,
)
from tests.constants.climbs import CLIMB_MAIN_LANE, CLIMB_MAIN_LANE_FACES, CLIMB_SHORT_LANE, CLIMB_SHORT_LANE_FACES
from tests.constants.features import (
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
)
from tests.constants.layout import (
    CIRCLE_CENTRE,
    CIRCLE_LAYOUT_FILE,
    CIRCLE_RADIUS,
    DENSE_CIRCLE_VERTEX_COUNT,
    FIXTURES_FOLDER,
    ROUNDED_RECTANGLE_LAYOUT_FILE,
)
from tests.constants.roads import ROADS_LAYOUT_FILE
from tests.constants.terrain import TERRACED_CIRCLE_LAYOUT_FILE

INTEGRATION_FOLDER = Path(__file__).resolve().parent / "integration"


def worker_group(item: pytest.Function) -> str:
    if BUILD_TERRAIN_FIXTURE in item.fixturenames:
        return BUILD_TERRAIN_FIXTURE
    return item.path.parent.name


def pytest_collection_modifyitems(items: list[pytest.Function]) -> None:
    for item in items:
        if item.path.is_relative_to(INTEGRATION_FOLDER):
            item.add_marker(pytest.mark.xdist_group(worker_group(item)))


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
def build_layout_path(fixtures_folder: Path) -> Path:
    return fixtures_folder / BUILD_LAYOUT_FILE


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
    height, width, max_slope, rim_offset, lip_offset, gap_taper, berm_surface, _ = FEATURE_SAFETY_BERM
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


def climb_lane(
    lane: tuple[str, float, float, float, float, float, float, str], faces: tuple[tuple[str, float], ...]
) -> ClimbLane:
    name, angle, grade, width, blend, run_out, run_in, surface = lane
    lane_faces = tuple(LaneFace(LAYOUT_FACE_NAMES[face], offset) for face, offset in faces)
    return ClimbLane(name, angle, lane_faces, grade, width, blend, run_out, run_in, surface)


def climb_lane_data(
    lane: tuple[str, float, float, float, float, float, float, str], faces: tuple[tuple[str, float], ...]
) -> dict[str, Any]:
    name, angle, grade, width, blend, run_out, run_in, surface = lane
    return {
        "name": name,
        "angle_degrees": angle,
        "faces": [{"face": face, "foot_offset": offset} for face, offset in faces],
        "grade": grade,
        "width": width,
        "blend": blend,
        "run_out": run_out,
        "run_in": run_in,
        "surface": surface,
    }


@pytest.fixture
def climbs() -> Climbs:
    return Climbs((
        climb_lane(CLIMB_MAIN_LANE, CLIMB_MAIN_LANE_FACES),
        climb_lane(CLIMB_SHORT_LANE, CLIMB_SHORT_LANE_FACES),
    ))


@pytest.fixture
def climbs_data() -> dict[str, Any]:
    return {
        "lanes": [
            climb_lane_data(CLIMB_MAIN_LANE, CLIMB_MAIN_LANE_FACES),
            climb_lane_data(CLIMB_SHORT_LANE, CLIMB_SHORT_LANE_FACES),
        ]
    }


@pytest.fixture
def surfaces() -> Surfaces:
    return Surfaces(SURFACE_NAMES, SurfaceZones(*SURFACE_ZONES))


@pytest.fixture
def surfaces_data() -> dict[str, Any]:
    return {
        "names": list(SURFACE_NAMES),
        "zones": dict(zip(("outside", "face", "shelf", "floor"), SURFACE_ZONES, strict=True)),
    }


@pytest.fixture
def forest() -> Forest:
    return Forest(
        FOREST_ROAD_CLEARANCE,
        FOREST_BAND_WIDTH,
        Trail(*FOREST_TRAIL),
        tuple(Viewpoint(*view) for view in FOREST_VIEWPOINTS),
    )


@pytest.fixture
def forest_data() -> dict[str, Any]:
    width, clearance, points, surface, max_grade, blend = FOREST_TRAIL
    return {
        "road_clearance": FOREST_ROAD_CLEARANCE,
        "band_width": FOREST_BAND_WIDTH,
        "trail": {
            "width": width,
            "clearance": clearance,
            "points": [list(point) for point in points],
            "surface": surface,
            "max_grade": max_grade,
            "blend": blend,
        },
        "viewpoints": [dict(zip(VIEWPOINT_FIELDS, view, strict=True)) for view in FOREST_VIEWPOINTS],
    }


@pytest.fixture
def anchors() -> Anchors:
    course_name, points = ANCHOR_COURSE
    pick_up_name, heap, distance, exit_gate = ANCHOR_PICK_UP
    entrance_road, rim_road, trail = ANCHOR_ROUTE_PATHS
    return Anchors(
        ANCHOR_START_MAX_SLOPE,
        EntranceAnchors(*ANCHOR_ENTRANCE),
        (Course(course_name, tuple(NamedPoint(name, position) for name, position in points)),),
        PickUp(pick_up_name, heap, distance, exit_gate),
        BenchmarkRoute(
            ANCHOR_ROUTE_SPACING,
            (
                PathLeg(entrance_road),
                PathLeg(rim_road, ANCHOR_ROUTE_RIM_TARGET, True),
                PathLeg(trail),
                AnchorLeg(ANCHOR_ROUTE_ANCHORS),
            ),
        ),
    )


@pytest.fixture
def anchors_data() -> dict[str, Any]:
    course_name, points = ANCHOR_COURSE
    pick_up_name, heap, distance, exit_gate = ANCHOR_PICK_UP
    entrance_road, rim_road, trail = ANCHOR_ROUTE_PATHS
    boom_gate, free_roam_start = ANCHOR_ENTRANCE
    return {
        "start_max_slope": ANCHOR_START_MAX_SLOPE,
        "entrance": {"boom_gate": boom_gate, "free_roam_start": free_roam_start},
        "courses": [
            {
                "name": course_name,
                "points": [{"name": name, "position": list(position)} for name, position in points],
            }
        ],
        "pick_up": {"name": pick_up_name, "heap": heap, "distance": distance, "exit_gate": list(exit_gate)},
        "benchmark_route": {
            "spacing": ANCHOR_ROUTE_SPACING,
            "legs": [
                {"path": entrance_road},
                {"path": rim_road, "to": list(ANCHOR_ROUTE_RIM_TARGET), "direction": "clockwise"},
                {"path": trail},
                {"anchors": list(ANCHOR_ROUTE_ANCHORS)},
            ],
        },
    }
