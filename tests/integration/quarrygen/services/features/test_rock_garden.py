import dataclasses
from pathlib import Path

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.forest.forest_mask import ForestPaths
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.layout_file import load_layout, save_layout
from quarrygen.services.layout.quarry_layout import Anchors, BoulderFill, Forest, QuarryLayout, RockGarden
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.rocks.quarry_rocks import QuarryRocks
from quarrygen.services.rocks.rock_piles import RockDropper, RockPiles
from tests.boulder_support import boulder_fill, with_rock_garden
from tests.carved_ground import CarvedGround
from tests.constants.features import (
    ROCK_GARDEN_ANGLES,
    ROCK_GARDEN_FAR_TRAIL,
    ROCK_GARDEN_FLOOR_ROCKS,
    ROCK_GARDEN_FLOOR_SIZE,
    ROCK_GARDEN_FLOOR_SIZE_TOLERANCE,
    ROCK_GARDEN_PIT_CENTRE,
    ROCK_GARDEN_ROCK_MARGIN,
    ROCK_GARDEN_SLOPE_SHARE,
    ROCK_GARDEN_WALL_CENTRES,
    ROCK_GARDEN_WALL_SIZE,
)
from tests.constants.layout import FLOAT_TOLERANCE
from tests.rock_support import rocks


def garden(angle: float = 0.0) -> RockGarden:
    return RockGarden(ROCK_GARDEN_PIT_CENTRE, 20.0, 10.0, angle, 0.5, 2.0, "Rock")


def local_points(shape: tuple[int, ...], value: RockGarden) -> FloatArray:
    angle = np.radians(value.angle_degrees)
    axes = np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
    grid = vertex_grid(shape[1] - 1.0, shape[0] - 1.0, 1.0)
    return np.asarray((grid - np.array(value.centre)) @ axes.T, dtype=np.float64)


def inside(local: FloatArray, value: RockGarden) -> BoolArray:
    return np.asarray((np.abs(local) <= np.array([value.length, value.width]) / 2.0).all(axis=-1))


def side_slopes(heights: FloatArray, value: RockGarden) -> FloatArray:
    gaps = np.array([value.length, value.width]) / 2.0 - np.abs(local_points(heights.shape, value))
    inset = gaps.min(axis=-1)
    nearest = gaps.argmin(axis=-1) * 2 + (local_points(heights.shape, value) > 0.0)[..., 0]
    nearest = np.where(gaps.argmin(axis=-1) == 1, 2 + (local_points(heights.shape, value)[..., 1] > 0.0), nearest % 2)
    on_side = (inset >= -FLOAT_TOLERANCE) & (inset <= value.side_width + FLOAT_TOLERANCE)
    whole = (
        on_side[:-1, :-1]
        & on_side[:-1, 1:]
        & on_side[1:, :-1]
        & (nearest[:-1, :-1] == nearest[:-1, 1:])
        & (nearest[:-1, :-1] == nearest[1:, :-1])
    )
    across = heights[:-1, 1:] - heights[:-1, :-1]
    up = heights[1:, :-1] - heights[:-1, :-1]
    return np.asarray(np.hypot(across, up)[whole], dtype=np.float64)


@pytest.fixture(scope="module", params=ROCK_GARDEN_ANGLES)
def dug(
    request: pytest.FixtureRequest, features_layout: QuarryLayout, features_ground: CarvedGround
) -> tuple[RockGarden, FeatureResult]:
    value = garden(request.param)
    return value, features_ground.featured(with_rock_garden(features_layout, value))


def ground_level(featured: FeatureResult) -> float:
    return float(featured.heights[int(ROCK_GARDEN_PIT_CENTRE[1]), int(ROCK_GARDEN_PIT_CENTRE[0])])


def test_apply_outside_the_rock_garden_are_unchanged(
    dug: tuple[RockGarden, FeatureResult], featured: FeatureResult
) -> None:
    value, result = dug
    outside = ~inside(local_points(result.heights.shape, value), value)

    np.testing.assert_array_equal(featured.heights[outside], result.heights[outside])


def test_apply_rock_garden_is_as_deep_as_asked_and_no_deeper(
    dug: tuple[RockGarden, FeatureResult], featured: FeatureResult
) -> None:
    value, result = dug
    within = inside(local_points(result.heights.shape, value), value)

    assert ground_level(featured) - value.depth == pytest.approx(float(np.min(result.heights[within])))


def test_apply_rock_garden_floor_is_the_size_inside_the_sides(
    dug: tuple[RockGarden, FeatureResult], featured: FeatureResult
) -> None:
    value, result = dug
    local = local_points(result.heights.shape, value)
    floor = inside(local, value) & (result.heights <= ground_level(featured) - value.depth + FLOAT_TOLERANCE)

    assert list(ROCK_GARDEN_FLOOR_SIZE) == pytest.approx(
        list(np.ptp(local[floor], axis=0)), abs=ROCK_GARDEN_FLOOR_SIZE_TOLERANCE
    )


def test_apply_rock_garden_sides_are_as_steep_as_depth_over_side_width(
    dug: tuple[RockGarden, FeatureResult],
) -> None:
    value, result = dug

    assert value.depth / value.side_width == pytest.approx(
        float(np.max(side_slopes(result.heights, value))), rel=ROCK_GARDEN_SLOPE_SHARE
    )


def test_apply_rock_garden_area_covers_the_rectangle(dug: tuple[RockGarden, FeatureResult]) -> None:
    value, result = dug
    areas = {area.name: area for area in result.areas}

    assert value.surface == areas["rock_garden"].surface
    np.testing.assert_array_equal(inside(local_points(result.heights.shape, value), value), areas["rock_garden"].mask)


def test_apply_give_the_ground_level_of_the_rock_garden(
    dug: tuple[RockGarden, FeatureResult], featured: FeatureResult
) -> None:
    _, result = dug

    assert ground_level(featured) == pytest.approx(result.garden_level)
    assert featured.garden_level is None


def test_quarry_heights_without_a_rock_garden_has_no_rock_garden_area(featured: FeatureResult) -> None:
    assert "rock_garden" not in [area.name for area in featured.areas]


@pytest.mark.parametrize("centre", ROCK_GARDEN_WALL_CENTRES)
def test_apply_rejects_a_rock_garden_across_the_pit_wall(
    centre: tuple[float, float], features_layout: QuarryLayout, features_ground: CarvedGround
) -> None:
    length, width = ROCK_GARDEN_WALL_SIZE
    value = dataclasses.replace(garden(), centre=centre, length=length, width=width)

    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden: leaves the floor$"):
        features_ground.featured(with_rock_garden(features_layout, value))


@pytest.mark.parametrize("boulders", [None, boulder_fill()])
def test_a_layout_with_a_rock_garden_round_trips_through_its_file(
    boulders: BoulderFill | None, features_layout_path: Path, tmp_path: Path
) -> None:
    value = with_rock_garden(load_layout(features_layout_path), dataclasses.replace(garden(30.0), boulders=boulders))
    save_layout(value, tmp_path / "layout.json")

    assert value == load_layout(tmp_path / "layout.json")


@pytest.mark.parametrize("angle", ROCK_GARDEN_ANGLES)
def test_floor_rocks_stay_off_the_rock_garden(
    angle: float,
    features_layout: QuarryLayout,
    features_ground: CarvedGround,
    features_terrain: PitHeightField,
    anchors: Anchors,
    forest: Forest,
    mocker: pytest_mock.MockerFixture,
) -> None:
    value = garden(angle)
    layout = dataclasses.replace(
        with_rock_garden(features_layout, value),
        rocks=rocks(floor_rocks=ROCK_GARDEN_FLOOR_ROCKS),
        anchors=anchors,
        forest=forest,
    )
    result = features_ground.featured(layout)
    subject = QuarryRocks(layout, features_terrain, HEIGHT_GRID_SPACING)
    start = Anchor(f"{anchors.pick_up.name}_start", *anchors.pick_up.exit_gate, 0.0, 0.0)
    trail = ForestPaths(np.array(ROCK_GARDEN_FAR_TRAIL), ())
    ground = subject.ground(result.heights, (), result.areas, trail, (start,))
    allows = mocker.spy(ground, "allows")
    reach = value.length / 2.0 + ROCK_GARDEN_ROCK_MARGIN

    placed = tuple(
        RockPiles(subject.rocks(), RockDropper(subject.rocks(), ground)).floor(
            np.array(value.centre) - reach, np.array(value.centre) + reach, subject.on_floor
        )
    )

    angle_radians = np.radians(value.angle_degrees)
    axes = np.array([[np.cos(angle_radians), np.sin(angle_radians)], [-np.sin(angle_radians), np.cos(angle_radians)]])
    half = np.array([value.length, value.width]) / 2.0
    found = (np.array([[rock.x, rock.y] for rock in placed]) - np.array(value.centre)) @ axes.T
    tried = (np.array([call.args[0] for call in allows.call_args_list]) - np.array(value.centre)) @ axes.T
    assert len(placed) > 0
    assert bool((np.abs(tried) <= half).all(axis=-1).any()) is True
    assert not (np.abs(found) <= half).all(axis=-1).any()
