import dataclasses

import numpy as np
import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING, TERRACE_FACE_COORDINATES, UPPER_FACE_INDEX
from quarrygen.services.climbs.climb_lanes import ClimbLaneSurveyor
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import quarry_heights
from quarrygen.services.features.rubble_slope import RubbleSlopeSurveyor
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import QuarryLayout, RubbleSlope, ShelfWidth
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import pit_height_field
from quarrygen.services.roads.normal_lines import NormalLines
from tests.constants.features import (
    RUBBLE_CORE_TOLERANCE,
    RUBBLE_WALL_LOWER,
    RUBBLE_WALL_ROUNDING,
    RUBBLE_WALL_SHELF_WIDTHS,
    RUBBLE_WALL_SLOPE,
    RUBBLE_WALL_UPPER,
)

SLOPES = {"upper": RubbleSlope(*RUBBLE_WALL_UPPER), "lower": RubbleSlope(*RUBBLE_WALL_LOWER)}


def with_slopes(layout: QuarryLayout, slopes: tuple[RubbleSlope, ...]) -> QuarryLayout:
    assert layout.terrace is not None
    assert layout.features is not None
    terrace = dataclasses.replace(
        layout.terrace,
        face_slope=RUBBLE_WALL_SLOPE,
        face_rounding=RUBBLE_WALL_ROUNDING,
        shelf_width=ShelfWidth(*RUBBLE_WALL_SHELF_WIDTHS, ()),
    )
    return dataclasses.replace(
        layout, terrace=terrace, features=dataclasses.replace(layout.features, rubble_slopes=slopes)
    )


@pytest.fixture(scope="module")
def plain(features_layout: QuarryLayout) -> FeatureResult:
    return quarry_heights(with_slopes(features_layout, ()))


@pytest.fixture(scope="module")
def sloped(features_layout: QuarryLayout) -> dict[str, FeatureResult]:
    return {face: quarry_heights(with_slopes(features_layout, (slope,))) for face, slope in SLOPES.items()}


@pytest.fixture(scope="module")
def grid(features_layout: QuarryLayout) -> FloatArray:
    return vertex_grid(features_layout.map_size.width, features_layout.map_size.depth, HEIGHT_GRID_SPACING)


def area_mask(result: FeatureResult, name: str) -> BoolArray:
    return next(area.mask for area in result.areas if area.name == name)


@pytest.mark.parametrize("face", list(SLOPES))
def test_quarry_heights_follow_the_rubble_slope_below_its_crest(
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
    features_layout: QuarryLayout, plain: FeatureResult, sloped: dict[str, FeatureResult], grid: FloatArray
) -> None:
    coordinates = pit_height_field(with_slopes(features_layout, ())).terrace_coordinate(grid)
    upper_bench = coordinates <= TERRACE_FACE_COORDINATES[UPPER_FACE_INDEX][1]

    cut = (plain.heights - sloped["lower"].heights)[upper_bench]

    assert 0.0 == pytest.approx(float(np.max(cut)), abs=RUBBLE_CORE_TOLERANCE)


@pytest.mark.parametrize("face", list(SLOPES))
def test_quarry_heights_with_a_rubble_slope_are_the_same_every_time(
    face: str, features_layout: QuarryLayout, sloped: dict[str, FeatureResult]
) -> None:
    again = quarry_heights(with_slopes(features_layout, (SLOPES[face],)))

    np.testing.assert_array_equal(sloped[face].heights, again.heights)
