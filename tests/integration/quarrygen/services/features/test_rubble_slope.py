import dataclasses
from collections.abc import Callable
from functools import cache

import numpy as np
import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING, LOWER_FACE_INDEX, TERRACE_FACE_COORDINATES, UPPER_FACE_INDEX
from quarrygen.services.climbs.climb_lanes import ClimbLaneSurveyor
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.rubble_slope import RubbleSlopeSurveyor
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import (
    ClimbLane,
    Climbs,
    LaneFace,
    QuarryLayout,
    RubbleSlope,
    ShelfWidth,
)
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import pit_height_field
from quarrygen.services.roads.normal_lines import NormalLines
from tests.carved_ground import CarvedGround, carved_ground
from tests.constants.features import (
    RUBBLE_CORE_TOLERANCE,
    RUBBLE_FAR_SHELF_WIDTHS,
    RUBBLE_NEAR_CREST_RADIUS,
    RUBBLE_NEAR_SHELF_WIDTHS,
    RUBBLE_WALL_ANGLE,
    RUBBLE_WALL_LOWER,
    RUBBLE_WALL_ROUNDING,
    RUBBLE_WALL_SHELF_WIDTHS,
    RUBBLE_WALL_SLOPE,
    RUBBLE_WALL_UPPER,
    WALL_LANE_BANK_SLOPE,
)

WallGrounds = Callable[[tuple[float, float]], CarvedGround]

SLOPES = {"upper": RubbleSlope(*RUBBLE_WALL_UPPER), "lower": RubbleSlope(*RUBBLE_WALL_LOWER)}


def with_slopes(
    layout: QuarryLayout,
    slopes: tuple[RubbleSlope, ...],
    shelf_widths: tuple[float, float] = RUBBLE_WALL_SHELF_WIDTHS,
) -> QuarryLayout:
    assert layout.terrace is not None
    assert layout.features is not None
    assert layout.roads is not None
    terrace = dataclasses.replace(
        layout.terrace,
        face_slope=RUBBLE_WALL_SLOPE,
        face_rounding=RUBBLE_WALL_ROUNDING,
        shelf_width=ShelfWidth(*shelf_widths, ()),
    )
    shoulder = dataclasses.replace(layout.roads.shoulder, cut_slope=RUBBLE_WALL_SLOPE)
    return dataclasses.replace(
        layout,
        terrace=terrace,
        roads=dataclasses.replace(layout.roads, shoulder=shoulder),
        features=dataclasses.replace(layout.features, rubble_slopes=slopes),
    )


@pytest.fixture(scope="module")
def grounds(features_layout: QuarryLayout) -> WallGrounds:
    return cache(lambda shelf_widths: carved_ground(with_slopes(features_layout, (), shelf_widths)))


@pytest.fixture(scope="module")
def sloped(features_layout: QuarryLayout, grounds: WallGrounds) -> dict[str, FeatureResult]:
    ground = grounds(RUBBLE_WALL_SHELF_WIDTHS)
    return {face: ground.featured(with_slopes(features_layout, (slope,))) for face, slope in SLOPES.items()}


@pytest.fixture(scope="module")
def grid(features_layout: QuarryLayout) -> FloatArray:
    return vertex_grid(features_layout.map_size.width, features_layout.map_size.depth, HEIGHT_GRID_SPACING)


def area_mask(result: FeatureResult, name: str) -> BoolArray:
    return next(area.mask for area in result.areas if area.name == name)


@pytest.mark.parametrize("face", list(SLOPES))
def test_apply_follows_the_rubble_slope_below_its_crest(
    face: str, features_layout: QuarryLayout, sloped: dict[str, FeatureResult], grid: FloatArray
) -> None:
    layout = with_slopes(features_layout, (SLOPES[face],))
    terrain = pit_height_field(layout)
    surveyor = ClimbLaneSurveyor(terrain, NormalLines(sample_outline(layout.outline)))
    geometry = RubbleSlopeSurveyor(terrain, surveyor).survey(SLOPES[face])
    stations = geometry.line.stations(grid)
    below = area_mask(sloped[face], SLOPES[face].name) & (stations >= geometry.section.crest_end())

    assert bool(np.any(below)) is True
    np.testing.assert_allclose(
        geometry.section.heights(stations[below]), sloped[face].heights[below], atol=RUBBLE_CORE_TOLERANCE
    )


def test_the_lower_rubble_slope_never_cuts_the_rim_and_the_upper_wall(
    grounds: WallGrounds, sloped: dict[str, FeatureResult]
) -> None:
    ground = grounds(RUBBLE_WALL_SHELF_WIDTHS)
    upper_bench = ground.terrace_coordinates <= TERRACE_FACE_COORDINATES[UPPER_FACE_INDEX][1]

    cut = (ground.featured(ground.layout).heights - sloped["lower"].heights)[upper_bench]

    assert 0.0 == pytest.approx(float(np.max(cut)), abs=RUBBLE_CORE_TOLERANCE)


def largest_change(changed: QuarryLayout, ground: CarvedGround, wall: BoolArray) -> float:
    return float(np.max(np.abs(ground.featured(changed).heights - ground.featured(ground.layout).heights)[wall]))


@pytest.mark.parametrize(
    ("face", "shelf_widths"), [("lower", RUBBLE_NEAR_SHELF_WIDTHS), ("upper", RUBBLE_FAR_SHELF_WIDTHS)]
)
def test_a_rubble_slope_leaves_the_other_wall_unchanged(
    face: str, shelf_widths: tuple[float, float], features_layout: QuarryLayout, grounds: WallGrounds
) -> None:
    slope = dataclasses.replace(SLOPES[face], crest_radius=RUBBLE_NEAR_CREST_RADIUS)
    ground = grounds(shelf_widths)
    coordinates = ground.terrace_coordinates
    walls = {
        "lower": coordinates <= TERRACE_FACE_COORDINATES[UPPER_FACE_INDEX][1],
        "upper": coordinates >= TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][0],
    }

    assert 0.0 == pytest.approx(
        largest_change(with_slopes(features_layout, (slope,), shelf_widths), ground, walls[face]),
        abs=RUBBLE_CORE_TOLERANCE,
    )


def test_a_banked_climb_lane_on_the_upper_wall_leaves_the_lower_wall_unchanged(
    grounds: WallGrounds,
) -> None:
    lane = ClimbLane(
        "wall_lane",
        RUBBLE_WALL_ANGLE,
        (LaneFace(UPPER_FACE_INDEX, 4.0),),
        grade=0.7,
        width=8.0,
        blend=3.0,
        run_out=6.0,
        run_in=12.0,
        surface="Gravel",
        foot_radius=10.0,
        crest_radius=RUBBLE_NEAR_CREST_RADIUS,
        bank_slope=WALL_LANE_BANK_SLOPE,
    )
    ground = grounds(RUBBLE_NEAR_SHELF_WIDTHS)

    assert ground.layout.climbs is None
    assert 0.0 == pytest.approx(
        largest_change(
            dataclasses.replace(ground.layout, climbs=Climbs((lane,))),
            ground,
            ground.terrace_coordinates >= TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][0],
        ),
        abs=RUBBLE_CORE_TOLERANCE,
    )


@pytest.mark.parametrize("face", list(SLOPES))
def test_apply_with_a_rubble_slope_is_the_same_every_time(
    face: str, features_layout: QuarryLayout, sloped: dict[str, FeatureResult], grounds: WallGrounds
) -> None:
    again = grounds(RUBBLE_WALL_SHELF_WIDTHS).featured(with_slopes(features_layout, (SLOPES[face],)))

    np.testing.assert_array_equal(sloped[face].heights, again.heights)
