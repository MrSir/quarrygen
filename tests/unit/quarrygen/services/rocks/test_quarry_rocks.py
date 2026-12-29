from types import SimpleNamespace
from typing import cast

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import (
    LAYOUT_LOBE_HOLLOW_KEY,
    LAYOUT_ROCK_GARDEN_KEY,
    LAYOUT_START_PAD_KEY,
    LOBE_MUD_AREA_SUFFIX,
    LOBE_WATER_AREA_SUFFIX,
    LOWER_FACE_INDEX,
    TERRACE_FACE_COORDINATES,
)
from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.forest.forest_mask import ForestPaths
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.rocks.quarry_rocks import QuarryRocks
from tests.constants.rocks import ROCK_GRID_SHAPE, ROCK_GRID_SPACING
from tests.rock_support import foot_rubble, rocks, spoil_heap

QUARRY_ROCKS = "quarrygen.services.rocks.quarry_rocks"


def area(name: str, row: int, column: int) -> SurfaceArea:
    mask = np.zeros(ROCK_GRID_SHAPE, dtype=np.bool_)
    mask[row, column] = True
    return SurfaceArea(name, "Gravel", mask)


def layout(**overrides: object) -> SimpleNamespace:
    heap = spoil_heap()
    values = {
        "rocks": rocks(),
        "features": SimpleNamespace(
            spoil_heaps=SimpleNamespace(heaps=(heap,)), rubble_slopes=(SimpleNamespace(name="rubble_slope"),)
        ),
        "climbs": SimpleNamespace(lanes=(SimpleNamespace(name="main_climb"),)),
        "anchors": SimpleNamespace(
            courses=(
                SimpleNamespace(
                    points=(SimpleNamespace(position=(10.0, 90.0)), SimpleNamespace(position=(30.0, 90.0)))
                ),
            ),
            pick_up=SimpleNamespace(name="pick_up", exit_gate=(70.0, 100.0)),
        ),
        "forest": SimpleNamespace(trail=SimpleNamespace(width=4.0)),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def quarry_rocks(value: SimpleNamespace, terrain: object = None) -> QuarryRocks:
    return QuarryRocks(cast(QuarryLayout, value), cast(PitHeightField, terrain), ROCK_GRID_SPACING)


def anchors() -> tuple[Anchor, ...]:
    return (Anchor("pick_up_start", 50.0, 100.0, 0.0, 0.0), Anchor("gate", 100.0, 20.0, 0.0, 0.0))


def test_rocks_need_a_rocks_section() -> None:
    with pytest.raises(LayoutFormatError, match="rocks: missing"):
        quarry_rocks(layout(rocks=None)).rocks()


def test_heaps_gives_the_named_heaps() -> None:
    assert (spoil_heap(),) == quarry_rocks(layout()).heaps(rocks())


@pytest.mark.parametrize("features", [None, SimpleNamespace(spoil_heaps=SimpleNamespace(heaps=()))])
def test_heaps_rejects_a_heap_the_features_do_not_have(features: object) -> None:
    with pytest.raises(LayoutFormatError, match="west_heap"):
        quarry_rocks(layout(features=features)).heaps(rocks())


@pytest.mark.parametrize("offset", [-0.1, 0.1])
def test_on_floor_is_inside_the_lower_face_toe(offset: float, mocker: pytest_mock.MockerFixture) -> None:
    terrain = mocker.MagicMock()
    toe = TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][1]
    terrain.terrace_coordinate.return_value = np.array([toe + offset])

    assert (offset > 0.0) == quarry_rocks(layout(), terrain).on_floor(np.array([1.0, 2.0]))


def test_areas_mark_the_pads_the_lanes_the_rubble_slopes_the_courses_the_pick_up_run_and_the_anchors() -> None:
    features = (
        area(LAYOUT_START_PAD_KEY, 5, 5),
        area("main_climb", 5, 45),
        area("rubble_slope", 25, 5),
        area("safety_berm", 5, 65),
    )

    mask = quarry_rocks(layout()).areas(ROCK_GRID_SHAPE, features, anchors())

    assert mask[5, 5]
    assert mask[5, 45]
    assert mask[25, 5]
    assert not mask[5, 65]
    assert mask[90, 20]
    assert mask[100, 60]
    assert mask[20, 100]
    assert not mask[50, 50]


@pytest.mark.parametrize("suffix", [LOBE_WATER_AREA_SUFFIX, LOBE_MUD_AREA_SUFFIX])
def test_areas_mark_the_lobe_hollow(suffix: str) -> None:
    features = (area(LAYOUT_LOBE_HOLLOW_KEY + suffix, 5, 25),)

    mask = quarry_rocks(layout()).areas(ROCK_GRID_SHAPE, features, anchors())

    assert mask[5, 25]


def test_areas_need_an_anchors_section() -> None:
    with pytest.raises(LayoutFormatError, match="anchors"):
        quarry_rocks(layout(anchors=None)).areas(ROCK_GRID_SHAPE, (), anchors())


def paths(mocker: pytest_mock.MockerFixture) -> ForestPaths:
    viewpoint = mocker.MagicMock()
    viewpoint.spur.return_value = np.array([[50.0, 20.0], [50.0, 40.0]])
    viewpoint.rim_point = np.array([50.0, 40.0])
    viewpoint.viewpoint.radius = 6.0
    return ForestPaths(np.array([[10.0, 20.0], [90.0, 20.0]]), (viewpoint,))


def test_trail_marks_the_trail_the_spurs_and_the_viewpoints(mocker: pytest_mock.MockerFixture) -> None:
    mask = quarry_rocks(layout()).trail(ROCK_GRID_SHAPE, paths(mocker))

    assert mask[20, 30]
    assert mask[22, 30]
    assert mask[30, 50]
    assert mask[40, 55]
    assert not mask[25, 30]
    assert not mask[40, 58]


def test_trail_needs_a_forest_section(mocker: pytest_mock.MockerFixture) -> None:
    with pytest.raises(LayoutFormatError, match="forest"):
        quarry_rocks(layout(forest=None)).trail(ROCK_GRID_SHAPE, paths(mocker))


@pytest.mark.parametrize("source", ["road", "area", "trail"])
def test_ground_keeps_rocks_off_roads_areas_and_the_trail(source: str, mocker: pytest_mock.MockerFixture) -> None:
    roads = (area("rim_road", 60, 60),) if source == "road" else ()
    features = (area(LAYOUT_START_PAD_KEY, 60, 60),) if source == "area" else ()
    trail = ForestPaths(np.array([[60.0, 60.0], [61.0, 60.0]]), ()) if source == "trail" else paths(mocker)

    ground = quarry_rocks(layout()).ground(np.zeros(ROCK_GRID_SHAPE), roads, features, trail, anchors())

    assert not ground.allows(np.array([60.0, 60.0]), 1.0)
    assert ground.allows(np.array([80.0, 60.0]), 1.0)


def test_foot_rubble_is_none_without_its_section(mocker: pytest_mock.MockerFixture) -> None:
    layer = mocker.patch(f"{QUARRY_ROCKS}.FootRubbleLayer")

    assert () == tuple(QuarryRocks.foot_rubble(rocks(), mocker.MagicMock(), None))
    layer.assert_not_called()


def test_foot_rubble_needs_walls(mocker: pytest_mock.MockerFixture) -> None:
    with pytest.raises(LayoutFormatError, match=r"^layout\.walls: missing$"):
        QuarryRocks.foot_rubble(rocks(foot_rubble=foot_rubble()), mocker.MagicMock(), None)


def test_foot_rubble_lies_at_the_foot_of_the_walls(mocker: pytest_mock.MockerFixture) -> None:
    layer = mocker.patch(f"{QUARRY_ROCKS}.FootRubbleLayer")
    value, dropper, walls = rocks(foot_rubble=foot_rubble()), mocker.MagicMock(), mocker.MagicMock()

    placed = QuarryRocks.foot_rubble(value, dropper, walls)

    layer.assert_called_once_with(value, foot_rubble(), dropper, walls)
    assert layer.return_value.place.return_value == placed


def test_place_gives_the_toe_the_heap_the_floor_and_then_the_foot_rocks(mocker: pytest_mock.MockerFixture) -> None:
    piles = mocker.patch(f"{QUARRY_ROCKS}.RockPiles")
    mocker.patch(f"{QUARRY_ROCKS}.sample_outline", return_value=np.array([[1.0, 2.0], [9.0, 8.0]]))
    mocker.patch.object(QuarryRocks, "ground")
    piles.return_value.toe.return_value = ("toe",)
    piles.return_value.heaps.return_value = ("heap",)
    piles.return_value.floor.return_value = ("floor",)
    rubble = mocker.patch.object(QuarryRocks, "foot_rubble", return_value=iter(("foot",)))
    walls = mocker.MagicMock()
    value = layout()
    value.outline = object()
    lines = (mocker.MagicMock(),)
    subject = quarry_rocks(value)

    result = subject.place(np.zeros(ROCK_GRID_SHAPE), (), (), mocker.MagicMock(), anchors(), lines, walls)

    assert ("toe", "heap", "floor", "foot") == result
    rubble.assert_called_once_with(value.rocks, mocker.ANY, walls)
    piles.return_value.toe.assert_called_once_with(lines)
    piles.return_value.heaps.assert_called_once_with((spoil_heap(),))
    low, high, on_floor = piles.return_value.floor.call_args.args
    np.testing.assert_array_equal([1.0, 2.0], low)
    np.testing.assert_array_equal([9.0, 8.0], high)
    assert subject.on_floor == on_floor


def test_areas_mark_the_rock_garden() -> None:
    features = (area(LAYOUT_ROCK_GARDEN_KEY, 5, 25),)

    mask = quarry_rocks(layout()).areas(ROCK_GRID_SHAPE, features, anchors())

    assert mask[5, 25]
