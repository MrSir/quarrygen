import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import (
    HEIGHT_GRID_SPACING,
    LOWER_FACE_INDEX,
    TERRACE_FACE_COORDINATES,
    UPPER_FACE_INDEX,
)
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    EdgeNoise,
    Hillside,
    NoiseLayer,
    QuarryLayout,
    Terrace,
)
from quarrygen.services.profile.pit_height_field import (
    PitHeightField,
    heights,
    on_pit_floor,
    pit_height_field,
)
from tests.constants.layout import UNIT_SQUARE_MAP_SIZE
from tests.constants.terrain import (
    COARSE_HEIGHT_SPACING,
    OUTLINE_DISTANCE_VALUES,
    PIT_ANGLES,
    PIT_DISTANCE_NOISE,
    PIT_DISTANCES,
    PIT_FACE_NOISE,
    PIT_FACE_WEIGHTS,
    PIT_FIELD_METHODS,
    PIT_PROFILE_HEIGHTS,
    PIT_RISES,
    PIT_SHELF_WIDTHS,
    TERRACE_BENCH_HEIGHTS,
    TERRACE_FACE_ROUNDING,
    TERRACE_FACE_SLOPE,
    TERRACE_FLOOR_HEIGHT,
    WRONG_DISTANCE_SHAPES,
)

PIT_HEIGHT_FIELD = "quarrygen.services.profile.pit_height_field"
DISTANCES = np.asarray(PIT_DISTANCES)
DISTANCE_NOISE_VALUES = np.asarray(PIT_DISTANCE_NOISE)
SHELF_WIDTHS = np.asarray(PIT_SHELF_WIDTHS)
RISES = np.asarray(PIT_RISES)
PROFILE_HEIGHTS = np.asarray(PIT_PROFILE_HEIGHTS)
FACE_WEIGHTS = np.asarray(PIT_FACE_WEIGHTS)
FACE_NOISE_VALUES = np.asarray(PIT_FACE_NOISE)
ANGLES = np.asarray(PIT_ANGLES)


def collaborators(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    parts = {
        name: mocker.MagicMock()
        for name in ("distance_field", "shelf_widths", "hillside", "profile", "distance_noise", "face_noise")
    }
    parts["distance_field"].evaluate.return_value = DISTANCES
    parts["distance_noise"].evaluate.return_value = DISTANCE_NOISE_VALUES
    parts["shelf_widths"].evaluate.return_value = SHELF_WIDTHS
    parts["hillside"].rise.return_value = RISES
    parts["profile"].height.return_value = PROFILE_HEIGHTS
    parts["profile"].face_weight.return_value = FACE_WEIGHTS
    parts["face_noise"].evaluate.return_value = FACE_NOISE_VALUES
    return parts


def field(terrace: Terrace, parts: dict[str, Any]) -> PitHeightField:
    return PitHeightField(
        terrace,
        parts["distance_field"],
        np.zeros(2),
        parts["shelf_widths"],
        parts["hillside"],
        parts["profile"],
        parts["distance_noise"],
        parts["face_noise"],
    )


@pytest.fixture
def pit_layout(quarry_layout: QuarryLayout, terrace: Terrace) -> QuarryLayout:
    return dataclasses.replace(quarry_layout, terrace=terrace)


def test_evaluate_adds_the_floor_the_profile_and_the_weighted_face_noise(
    terrace: Terrace,
    mocker: pytest_mock.MockerFixture,
) -> None:
    angles = mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    parts = collaborators(mocker)

    result = field(terrace, parts).evaluate(np.zeros((2, 2)))

    angles.assert_called_once()
    np.testing.assert_allclose(TERRACE_FLOOR_HEIGHT + PROFILE_HEIGHTS + FACE_WEIGHTS * FACE_NOISE_VALUES, result)


@pytest.mark.parametrize("method", ["height", "face_weight"])
def test_evaluate_gives_the_profile_the_noisy_distance_and_both_benches(
    method: str,
    terrace: Terrace,
    mocker: pytest_mock.MockerFixture,
) -> None:
    angles = mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    parts = collaborators(mocker)

    field(terrace, parts).evaluate(np.zeros((2, 2)))

    angles.assert_called_once()
    np.testing.assert_allclose(
        [
            DISTANCES + DISTANCE_NOISE_VALUES,
            SHELF_WIDTHS,
            TERRACE_BENCH_HEIGHTS[0] + RISES,
            np.full(2, TERRACE_BENCH_HEIGHTS[1]),
        ],
        list(getattr(parts["profile"], method).call_args.args),
    )


def test_evaluate_reads_the_shelf_width_at_the_angle_round_the_pit_centre(
    terrace: Terrace,
    mocker: pytest_mock.MockerFixture,
) -> None:
    angles = mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    parts = collaborators(mocker)
    points = np.ones((2, 2))

    field(terrace, parts).evaluate(points)

    np.testing.assert_allclose(points, angles.call_args.args[0])
    np.testing.assert_allclose(np.zeros(2), angles.call_args.args[1])
    parts["shelf_widths"].evaluate.assert_called_once_with(ANGLES)


def test_pit_height_field_needs_a_terrace(pit_layout: QuarryLayout) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        pit_height_field(dataclasses.replace(pit_layout, terrace=None))

    assert "layout.terrace: missing" == str(error_info.value)


def test_pit_height_field_builds_the_profile_from_the_terrace(
    pit_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    ramp_class = mocker.patch(f"{PIT_HEIGHT_FIELD}.RoundedRamp")
    profile_class = mocker.patch(f"{PIT_HEIGHT_FIELD}.TerraceProfile")

    result = pit_height_field(pit_layout)

    ramp_class.assert_called_once_with(TERRACE_FACE_ROUNDING)
    profile_class.assert_called_once_with(TERRACE_FACE_SLOPE, ramp_class.return_value)
    assert isinstance(result, PitHeightField) is True


def test_pit_height_field_uses_a_flat_hillside_when_there_is_none(
    pit_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    plane = mocker.patch(f"{PIT_HEIGHT_FIELD}.HillsidePlane.through_lowest_vertex")

    pit_height_field(pit_layout)

    assert Hillside.flat() == plane.call_args.args[0]


def test_pit_height_field_uses_the_layout_hillside(
    pit_layout: QuarryLayout,
    hillside: Hillside,
    mocker: pytest_mock.MockerFixture,
) -> None:
    plane = mocker.patch(f"{PIT_HEIGHT_FIELD}.HillsidePlane.through_lowest_vertex")

    pit_height_field(dataclasses.replace(pit_layout, hillside=hillside))

    assert hillside == plane.call_args.args[0]


def test_pit_height_field_is_silent_when_there_is_no_edge_noise(
    pit_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    noise_class = mocker.patch(f"{PIT_HEIGHT_FIELD}.ValueNoise2D")

    pit_height_field(pit_layout)

    assert [NoiseLayer.silent(), NoiseLayer.silent()] == [call.args[0] for call in noise_class.call_args_list]


def test_pit_height_field_uses_the_distance_then_the_face_noise(
    pit_layout: QuarryLayout,
    edge_noise: EdgeNoise,
    mocker: pytest_mock.MockerFixture,
) -> None:
    noise_class = mocker.patch(f"{PIT_HEIGHT_FIELD}.ValueNoise2D")

    pit_height_field(dataclasses.replace(pit_layout, edge_noise=edge_noise))

    assert [edge_noise.distance, edge_noise.face] == [call.args[0] for call in noise_class.call_args_list]


def test_heights_evaluates_the_field_on_the_map_vertex_grid(
    pit_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    grid = mocker.patch(f"{PIT_HEIGHT_FIELD}.vertex_grid")
    field_factory = mocker.patch(f"{PIT_HEIGHT_FIELD}.pit_height_field")

    result = heights(pit_layout, COARSE_HEIGHT_SPACING)

    grid.assert_called_once_with(*UNIT_SQUARE_MAP_SIZE, COARSE_HEIGHT_SPACING)
    field_factory.assert_called_once_with(pit_layout)
    field_factory.return_value.evaluate.assert_called_once_with(grid.return_value, None)
    assert field_factory.return_value.evaluate.return_value == result


def test_heights_defaults_to_the_landscape_vertex_spacing(
    pit_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    grid = mocker.patch(f"{PIT_HEIGHT_FIELD}.vertex_grid")
    field_factory = mocker.patch(f"{PIT_HEIGHT_FIELD}.pit_height_field")

    heights(pit_layout)

    grid.assert_called_once_with(*UNIT_SQUARE_MAP_SIZE, HEIGHT_GRID_SPACING)
    field_factory.assert_called_once_with(pit_layout)


def test_heights_gives_the_field_the_given_outline_distances(
    pit_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    grid = mocker.patch(f"{PIT_HEIGHT_FIELD}.vertex_grid")
    field_factory = mocker.patch(f"{PIT_HEIGHT_FIELD}.pit_height_field")

    heights(pit_layout, COARSE_HEIGHT_SPACING, DISTANCES)

    field_factory.return_value.evaluate.assert_called_once_with(grid.return_value, DISTANCES)


def test_outline_distances_are_those_of_the_distance_field(terrace: Terrace, mocker: pytest_mock.MockerFixture) -> None:
    parts = collaborators(mocker)
    points = np.zeros((2, 2))

    result = field(terrace, parts).outline_distances(points)

    assert DISTANCES is result
    parts["distance_field"].evaluate.assert_called_once_with(points)


def profile_calls(parts: dict[str, Any]) -> list[list[Any]]:
    return [list(call.args) for call in parts["profile"].mock_calls if call.args]


@pytest.mark.parametrize("values", OUTLINE_DISTANCE_VALUES)
@pytest.mark.parametrize("method", PIT_FIELD_METHODS)
def test_given_outline_distances_reach_the_profile_as_measured_ones_do(
    method: str, values: tuple[float, float], terrace: Terrace, mocker: pytest_mock.MockerFixture
) -> None:
    mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    measured, given = collaborators(mocker), collaborators(mocker)
    measured["distance_field"].evaluate.return_value = np.asarray(values)

    getattr(field(terrace, measured), method)(np.zeros((2, 2)))
    getattr(field(terrace, given), method)(np.zeros((2, 2)), np.asarray(values))

    given["distance_field"].evaluate.assert_not_called()
    np.testing.assert_array_equal(profile_calls(measured), profile_calls(given))


@pytest.mark.parametrize("shape", WRONG_DISTANCE_SHAPES)
@pytest.mark.parametrize("method", PIT_FIELD_METHODS)
def test_outline_distances_of_another_shape_than_the_points_are_refused(
    method: str, shape: tuple[int, ...], terrace: Terrace, mocker: pytest_mock.MockerFixture
) -> None:
    parts = collaborators(mocker)

    with pytest.raises(ValueError, match="outline distances") as error_info:
        getattr(field(terrace, parts), method)(np.zeros((2, 2)), np.zeros(shape))

    assert "outline distances must hold one value for each point" == str(error_info.value)
    assert [] == parts["profile"].mock_calls


def test_pit_centre(terrace: Terrace, mocker: pytest_mock.MockerFixture) -> None:
    centre = np.array([3.0, 4.0])
    parts = collaborators(mocker)

    result = PitHeightField(
        terrace,
        parts["distance_field"],
        centre,
        parts["shelf_widths"],
        parts["hillside"],
        parts["profile"],
        parts["distance_noise"],
        parts["face_noise"],
    ).pit_centre

    assert centre is result


def test_shelf_height_is_the_floor_plus_the_lower_bench(terrace: Terrace, mocker: pytest_mock.MockerFixture) -> None:
    assert TERRACE_FLOOR_HEIGHT + TERRACE_BENCH_HEIGHTS[1] == field(terrace, collaborators(mocker)).shelf_height


def test_terrace_coordinate_is_the_profile_coordinate(terrace: Terrace, mocker: pytest_mock.MockerFixture) -> None:
    angles = mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    parts = collaborators(mocker)

    result = field(terrace, parts).terrace_coordinate(np.zeros((2, 2)))

    angles.assert_called_once()
    assert parts["profile"].terrace_coordinate.return_value == result


def test_terrace_coordinate_gives_the_profile_the_same_inputs_as_evaluate(
    terrace: Terrace,
    mocker: pytest_mock.MockerFixture,
) -> None:
    angles = mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    parts = collaborators(mocker)

    field(terrace, parts).terrace_coordinate(np.zeros((2, 2)))

    angles.assert_called_once()
    np.testing.assert_allclose(
        [
            DISTANCES + DISTANCE_NOISE_VALUES,
            SHELF_WIDTHS,
            TERRACE_BENCH_HEIGHTS[0] + RISES,
            np.full(2, TERRACE_BENCH_HEIGHTS[1]),
        ],
        list(parts["profile"].terrace_coordinate.call_args.args),
    )


def test_floor_height_is_the_terrace_floor(terrace: Terrace, mocker: pytest_mock.MockerFixture) -> None:
    assert TERRACE_FLOOR_HEIGHT == field(terrace, collaborators(mocker)).floor_height


@pytest.mark.parametrize(
    ("face", "expected"),
    [
        (UPPER_FACE_INDEX, TERRACE_FLOOR_HEIGHT + TERRACE_BENCH_HEIGHTS[1]),
        (LOWER_FACE_INDEX, TERRACE_FLOOR_HEIGHT),
    ],
)
def test_face_bottom_is_the_shelf_for_the_upper_face_and_the_floor_for_the_lower(
    face: int, expected: float, terrace: Terrace, mocker: pytest_mock.MockerFixture
) -> None:
    assert expected == field(terrace, collaborators(mocker)).face_bottom(face)


def test_edge_depths_are_the_profile_edge_depths(terrace: Terrace, mocker: pytest_mock.MockerFixture) -> None:
    angles = mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    parts = collaborators(mocker)

    result = field(terrace, parts).edge_depths(np.zeros((2, 2)))

    angles.assert_called_once()
    assert parts["profile"].edge_depths.return_value == result


def test_edge_depths_give_the_profile_the_same_inputs_as_evaluate(
    terrace: Terrace,
    mocker: pytest_mock.MockerFixture,
) -> None:
    angles = mocker.patch(f"{PIT_HEIGHT_FIELD}.polar_angles", return_value=ANGLES)
    parts = collaborators(mocker)

    field(terrace, parts).edge_depths(np.zeros((2, 2)))

    angles.assert_called_once()
    np.testing.assert_allclose(
        [
            DISTANCES + DISTANCE_NOISE_VALUES,
            SHELF_WIDTHS,
            TERRACE_BENCH_HEIGHTS[0] + RISES,
            np.full(2, TERRACE_BENCH_HEIGHTS[1]),
        ],
        list(parts["profile"].edge_depths.call_args.args),
    )


def test_on_pit_floor_is_past_the_toe_of_the_lower_face(mocker: pytest_mock.MockerFixture) -> None:
    terrain = mocker.MagicMock()
    toe = TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][1]
    terrain.terrace_coordinate.return_value = np.array([toe - 0.1, toe, toe + 0.1])
    found = np.zeros((3, 2))

    np.testing.assert_array_equal([False, False, True], on_pit_floor(terrain, found))
    terrain.terrace_coordinate.assert_called_once_with(found)
