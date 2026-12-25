import numpy as np
import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING, LOWER_FACE_INDEX, TERRACE_FACE_COORDINATES
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.quarry_layout import QuarryLayout, Roads
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.road import Road
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import RoadNetwork
from tests.constants.layout import FLOAT_TOLERANCE
from tests.constants.roads import (
    CORNER_CELLS,
    GRADE_BASELINE,
    JUNCTION_COUNT,
    JUNCTION_DISTANCE_TOLERANCE,
    JUNCTION_HEIGHT_TOLERANCE,
    LEVEL_ACROSS_ROAD_STEPS,
    MAX_RAMP_GRADE,
    MIN_FLOOR_RAMP_ANGLE_DEGREES,
    MIN_RAMP_GRADE,
    SHOULDER_SLOPE_TOLERANCE,
)
from tests.constants.terrain import HEIGHT_TOLERANCE
from tests.road_survey import (
    CarvedGrades,
    GridSampler,
    JunctionSurvey,
    LevelAcrossRoad,
    PitAngles,
    RoadGraph,
    RoadSurvey,
)

RAMPS = ["entrance_ramp", "floor_ramp"]
ROADS = [
    "entrance_road",
    "rim_road",
    "shelf_loop",
    "entrance_ramp_top_link",
    "entrance_ramp_foot_link",
    "floor_ramp_top_link",
    "entrance_ramp",
    "floor_ramp",
]


def floor_height(layout: QuarryLayout) -> float:
    assert layout.terrace is not None
    return layout.terrace.floor_height


@pytest.mark.parametrize("name", RAMPS)
def test_ramp_grade_along_the_centreline_is_eight_to_ten_percent(name: str, roads_by_name: dict[str, Road]) -> None:
    ramp = roads_by_name[name]

    grades = -np.diff(ramp.heights()) / np.diff(ramp.stations())

    assert [True, True] == [bool(np.min(grades) >= MIN_RAMP_GRADE), bool(np.max(grades) <= MAX_RAMP_GRADE)]


@pytest.mark.parametrize("name", RAMPS)
def test_carved_ramp_grade_along_the_centreline_is_eight_to_ten_percent(
    name: str,
    roads_by_name: dict[str, Road],
    carved_heights: FloatArray,
) -> None:
    grades = CarvedGrades(GridSampler(carved_heights, HEIGHT_GRID_SPACING), GRADE_BASELINE, HEIGHT_GRID_SPACING).grades(
        roads_by_name[name]
    )

    assert [True, True] == [bool(np.min(grades) >= MIN_RAMP_GRADE), bool(np.max(grades) <= MAX_RAMP_GRADE)]


@pytest.mark.parametrize("name", ROADS)
def test_crossfall_across_each_road_is_at_most_the_crossfall(
    name: str,
    roads_by_name: dict[str, Road],
    roads_section: Roads,
    survey: RoadSurvey,
) -> None:
    crossfalls = survey.crossfalls(roads_by_name[name])

    assert [True, True] == [
        bool(crossfalls.size > 0),
        bool(np.max(np.abs(crossfalls)) <= roads_section.crossfall + FLOAT_TOLERANCE),
    ]


def test_floor_ramp_starts_opposite_the_entrance_road_junction(
    network: RoadNetwork,
    roads_field: PitHeightField,
) -> None:
    angle = PitAngles(roads_field.pit_centre).between(
        network.floor_ramp.ramp.centreline[0],
        network.entrance_road.centreline[-1],
    )

    assert angle > MIN_FLOOR_RAMP_ANGLE_DEGREES


def test_floor_ramp_starts_opposite_the_map_edge_entrance(network: RoadNetwork, roads_field: PitHeightField) -> None:
    angle = PitAngles(roads_field.pit_centre).between(
        network.floor_ramp.ramp.centreline[0],
        network.entrance_road.centreline[0],
    )

    assert angle > MIN_FLOOR_RAMP_ANGLE_DEGREES


def test_shelf_loop_is_closed(network: RoadNetwork) -> None:
    assert network.shelf_loop.is_closed() is True


def test_shelf_loop_is_at_the_shelf_height(network: RoadNetwork, roads_field: PitHeightField) -> None:
    loop_heights = network.shelf_loop.heights()

    np.testing.assert_allclose(
        np.full_like(loop_heights, roads_field.shelf_height), loop_heights, atol=HEIGHT_TOLERANCE
    )


def test_carved_shelf_loop_is_the_shelf_height_less_the_crossfall(
    network: RoadNetwork,
    roads_field: PitHeightField,
    roads_section: Roads,
    survey: RoadSurvey,
) -> None:
    surface = survey.surface_heights(network.shelf_loop)
    lowest = roads_field.shelf_height - roads_section.crossfall * network.shelf_loop.width / 2.0

    assert [True, True] == [
        bool(np.min(surface) >= lowest - FLOAT_TOLERANCE),
        bool(np.max(surface) <= roads_field.shelf_height + FLOAT_TOLERANCE),
    ]


def test_floor_ramp_is_reachable_from_the_entrance_road_along_the_road_graph(network: RoadNetwork) -> None:
    reachable = RoadGraph(network.junctions()).reachable_from(network.entrance_road.name)

    assert set(ROADS) == reachable


@pytest.mark.parametrize("pair", range(JUNCTION_COUNT))
def test_each_junction_footprints_overlap(
    pair: int,
    network: RoadNetwork,
    footprints: dict[str, BoolArray],
) -> None:
    first, second = network.junctions()[pair]

    assert bool(np.any(footprints[first] & footprints[second])) is True


@pytest.mark.parametrize("pair", range(JUNCTION_COUNT))
def test_each_junction_meets_at_one_place_and_one_height(
    pair: int,
    network: RoadNetwork,
    roads_by_name: dict[str, Road],
) -> None:
    first, second = network.junctions()[pair]

    distance, height_gap = JunctionSurvey().closest_approach(roads_by_name[first], roads_by_name[second])

    assert [True, True] == [distance <= JUNCTION_DISTANCE_TOLERANCE, abs(height_gap) <= JUNCTION_HEIGHT_TOLERANCE]


def test_floor_ramp_ends_on_the_floor(
    network: RoadNetwork,
    roads_layout: QuarryLayout,
    roads_field: PitHeightField,
) -> None:
    ramp = network.floor_ramp.ramp

    assert [floor_height(roads_layout), True] == [
        pytest.approx(float(ramp.heights()[-1]), abs=HEIGHT_TOLERANCE),
        bool(roads_field.terrace_coordinate(ramp.centreline[-1:])[0] >= TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][1]),
    ]


@pytest.mark.parametrize("name", ROADS)
def test_shoulder_is_never_steeper_than_the_shoulder_slope_or_the_terrain(
    name: str,
    roads_by_name: dict[str, Road],
    roads_section: Roads,
    survey: RoadSurvey,
) -> None:
    excess = survey.shoulder_excess(roads_by_name[name], roads_section.shoulder)

    assert float(np.max(excess, initial=0.0)) <= SHOULDER_SLOPE_TOLERANCE


def test_shelf_loop_full_width_lies_on_the_level_shelf(network: RoadNetwork, roads_field: PitHeightField) -> None:
    deviations = LevelAcrossRoad(roads_field, LEVEL_ACROSS_ROAD_STEPS).deviations(
        network.shelf_loop,
        roads_field.shelf_height,
    )

    assert float(np.max(deviations)) <= HEIGHT_TOLERANCE


def test_road_areas_give_roads_and_links_the_road_surface_and_ramps_the_ramp_surface(
    surface_areas: tuple[SurfaceArea, ...],
    roads_section: Roads,
) -> None:
    expected = {name: roads_section.surfaces.ramp if name in RAMPS else roads_section.surfaces.road for name in ROADS}

    assert expected == {area.name: area.surface for area in surface_areas}


def test_road_areas_cover_each_road(surface_areas: tuple[SurfaceArea, ...], bare_heights: FloatArray) -> None:
    assert [(bare_heights.shape, True)] * len(ROADS) == [
        (area.mask.shape, bool(np.any(area.mask))) for area in surface_areas
    ]


def test_heights_with_roads_keeps_the_grid_and_the_ground_far_from_the_roads(
    carved_heights: FloatArray,
    bare_heights: FloatArray,
) -> None:
    corners = (slice(0, CORNER_CELLS), slice(0, CORNER_CELLS))

    assert bare_heights.shape == carved_heights.shape
    np.testing.assert_array_equal(bare_heights[corners], carved_heights[corners])


def test_heights_with_roads_changes_the_ground_under_the_roads(
    carved_heights: FloatArray,
    bare_heights: FloatArray,
    footprints: dict[str, BoolArray],
) -> None:
    changed = np.abs(carved_heights - bare_heights) > FLOAT_TOLERANCE

    assert [True] * len(ROADS) == [bool(np.any(changed & mask)) for mask in footprints.values()]
