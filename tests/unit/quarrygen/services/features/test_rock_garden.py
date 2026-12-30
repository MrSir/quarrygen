import dataclasses
import math

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import LOWER_FACE_INDEX, TERRACE_FACE_COORDINATES
from quarrygen.services.features.rock_garden import RockGardenFeature
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import RockGarden
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.features import ROCK_GARDEN_GRID_SHAPE, ROCK_GARDEN_GROUND_GRADE
from tests.constants.layout import FLOAT_TOLERANCE

GARDEN = RockGarden((30.0, 20.0), 20.0, 10.0, 0.0, 0.5, 2.0, "Rock")
TOE = TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][1]


def points() -> FloatArray:
    rows, columns = ROCK_GARDEN_GRID_SHAPE
    return vertex_grid(columns - 1.0, rows - 1.0, 1.0)


def sloping_ground() -> FloatArray:
    return np.asarray(points() @ np.array(ROCK_GARDEN_GROUND_GRADE), dtype=np.float64)


def feature(mocker: pytest_mock.MockerFixture, garden: RockGarden = GARDEN) -> RockGardenFeature:
    terrain = mocker.MagicMock()
    terrain.terrace_coordinate.side_effect = lambda found: np.full(found.shape[:-1], TOE + 1.0)
    return RockGardenFeature(garden, terrain, GridWindows(ROCK_GARDEN_GRID_SHAPE, 1.0), 1.0)


@pytest.mark.parametrize(
    ("angle", "point", "expected"),
    [
        (0.0, (30.0, 20.0), 5.0),
        (0.0, (39.0, 20.0), 1.0),
        (0.0, (30.0, 24.0), 1.0),
        (0.0, (41.0, 20.0), -1.0),
        (90.0, (30.0, 29.0), 1.0),
        (90.0, (34.0, 20.0), 1.0),
        (180.0, (21.0, 20.0), 1.0),
        (-90.0, (30.0, 11.0), 1.0),
        (45.0, (30.0 + 9.0 / math.sqrt(2.0), 20.0 + 9.0 / math.sqrt(2.0)), 1.0),
        (45.0, (30.0 - 4.0 / math.sqrt(2.0), 20.0 + 4.0 / math.sqrt(2.0)), 1.0),
    ],
)
def test_insets_run_the_length_counterclockwise_from_east(
    angle: float, point: tuple[float, float], expected: float, mocker: pytest_mock.MockerFixture
) -> None:
    subject = feature(mocker, dataclasses.replace(GARDEN, angle_degrees=angle))

    assert expected == pytest.approx(float(subject.insets(np.array(point))), abs=FLOAT_TOLERANCE)


def test_apply_falls_in_a_straight_line_from_the_rim_to_the_floor(mocker: pytest_mock.MockerFixture) -> None:
    result = feature(mocker).apply(np.full(ROCK_GARDEN_GRID_SHAPE, 3.0))

    np.testing.assert_allclose([3.0, 3.0, 2.75, 2.5, 2.5], result.heights[20, [19, 20, 21, 22, 30]])
    np.testing.assert_allclose([3.0, 3.0, 2.75, 2.5], result.heights[[14, 15, 16, 17], 30])


def test_apply_levels_the_floor_below_the_ground_at_the_centre(mocker: pytest_mock.MockerFixture) -> None:
    subject = feature(mocker)
    bottom = float(np.array(GARDEN.centre) @ np.array(ROCK_GARDEN_GROUND_GRADE)) - GARDEN.depth

    result = subject.apply(sloping_ground())

    np.testing.assert_allclose(bottom, result.heights[subject.insets(points()) >= GARDEN.side_width])


@pytest.mark.parametrize("angle", [-180.0, -37.0, 0.0, 30.0, 45.0, 180.0])
def test_apply_leaves_the_ground_outside_the_rectangle_unchanged(
    angle: float, mocker: pytest_mock.MockerFixture
) -> None:
    subject = feature(mocker, dataclasses.replace(GARDEN, angle_degrees=angle))
    ground = sloping_ground()

    result = subject.apply(ground)

    np.testing.assert_array_equal(
        ground[subject.insets(points()) <= 0.0], result.heights[subject.insets(points()) <= 0.0]
    )


def test_apply_gives_the_ground_level_at_the_centre(mocker: pytest_mock.MockerFixture) -> None:
    expected = float(np.array(GARDEN.centre) @ np.array(ROCK_GARDEN_GROUND_GRADE))

    assert expected == pytest.approx(feature(mocker).apply(sloping_ground()).garden_level)


def test_apply_does_not_change_the_given_heights(mocker: pytest_mock.MockerFixture) -> None:
    ground = sloping_ground()

    feature(mocker).apply(ground)

    np.testing.assert_array_equal(sloping_ground(), ground)


def test_apply_returns_the_rectangle_as_its_area(mocker: pytest_mock.MockerFixture) -> None:
    subject = feature(mocker)

    result = subject.apply(sloping_ground())

    assert [("rock_garden", "Rock")] == [(area.name, area.surface) for area in result.areas]
    np.testing.assert_array_equal(subject.insets(points()) >= 0.0, result.areas[0].mask)


@pytest.mark.parametrize("off_floor", [(20.0, 15.0), (40.0, 25.0), (30.0, 15.0), (30.0, 20.0)])
def test_a_rectangle_with_a_point_off_the_floor_is_rejected(
    off_floor: tuple[float, float], mocker: pytest_mock.MockerFixture
) -> None:
    terrain = mocker.MagicMock()
    terrain.terrace_coordinate.side_effect = lambda found: np.where(
        np.linalg.norm(found - np.array(off_floor), axis=-1) < 0.5, TOE, TOE + 1.0
    )

    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden: leaves the floor$"):
        RockGardenFeature(GARDEN, terrain, GridWindows(ROCK_GARDEN_GRID_SHAPE, 1.0), 1.0)
