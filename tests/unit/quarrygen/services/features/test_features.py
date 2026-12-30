import dataclasses
from unittest.mock import MagicMock

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import FeatureSet, apply, feature_set, quarry_heights
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Climbs,
    Features,
    QuarryLayout,
    RubbleSlope,
)
from quarrygen.services.roads.road_footprint import SurfaceArea
from tests.constants.build import SHAPE
from tests.constants.features import FEATURES, RUBBLE_TEST
from tests.constants.roads import ROAD_SURFACES
from tests.constants.terrain import COARSE_HEIGHT_SPACING


def area(name: str) -> SurfaceArea:
    return SurfaceArea(name, ROAD_SURFACES[0], np.zeros(SHAPE, dtype=np.bool_))


def test_feature_set_apply_runs_the_features_in_order_on_each_result(mocker: pytest_mock.MockerFixture) -> None:
    heights = [np.full(SHAPE, float(index)) for index in range(3)]
    first = mocker.MagicMock()
    second = mocker.MagicMock()
    first.apply.return_value = FeatureResult(heights[1], (area("first"),))
    second.apply.return_value = FeatureResult(heights[2], (area("second"), area("third")))

    result = FeatureSet((first, second)).apply(heights[0])

    first.apply.assert_called_once_with(heights[0])
    second.apply.assert_called_once_with(heights[1])
    assert heights[2] is result.heights
    assert ["first", "second", "third"] == [found.name for found in result.areas]


@pytest.mark.parametrize(
    ("levels", "expected"),
    [((None, None), None), ((0.0, None), 0.0), ((None, -2.0), -2.0), ((1.0, None, None), 1.0)],
)
def test_feature_set_apply_keeps_the_ground_level_of_the_rock_garden(
    levels: tuple[float | None, ...], expected: float | None, mocker: pytest_mock.MockerFixture
) -> None:
    features = tuple(mocker.MagicMock() for _ in levels)
    for feature, level in zip(features, levels, strict=True):
        feature.apply.return_value = FeatureResult(np.zeros(SHAPE), (), level)

    assert expected == FeatureSet(features).apply(np.zeros(SHAPE)).garden_level


def test_feature_set_apply_without_features_keeps_the_heights() -> None:
    heights = np.ones(SHAPE)

    result = FeatureSet(()).apply(heights)

    assert (heights, ()) == (result.heights, result.areas)


def test_feature_set_passes_given_lanes_without_surveying(
    features_layout: QuarryLayout,
    climbs: Climbs,
    collaborators: dict[str, MagicMock],
    mocker: pytest_mock.MockerFixture,
) -> None:
    lanes = (mocker.MagicMock(),)

    feature_set(dataclasses.replace(features_layout, climbs=climbs), (), SHAPE, HEIGHT_GRID_SPACING, lanes)

    collaborators["climb_lanes"].assert_not_called()
    assert lanes == collaborators["FeatureSetBuilder"].call_args.args[7]


def test_feature_set_surveys_the_lanes_of_a_layout_with_climbs(
    features_layout: QuarryLayout, climbs: Climbs, collaborators: dict[str, MagicMock]
) -> None:
    layout = dataclasses.replace(features_layout, climbs=climbs)

    feature_set(layout, (), SHAPE)

    collaborators["climb_lanes"].assert_called_once_with(layout)
    assert collaborators["climb_lanes"].return_value == collaborators["FeatureSetBuilder"].call_args.args[7]


def test_feature_set_without_climbs_builds_no_lanes(
    features_layout: QuarryLayout, collaborators: dict[str, MagicMock]
) -> None:
    feature_set(features_layout, (), SHAPE)

    collaborators["climb_lanes"].assert_not_called()
    assert () == collaborators["FeatureSetBuilder"].call_args.args[7]


def test_feature_set_cuts_the_lips_on_a_given_network(
    features_layout: QuarryLayout, collaborators: dict[str, MagicMock], mocker: pytest_mock.MockerFixture
) -> None:
    network = mocker.MagicMock()
    collaborators["cut_lips"].return_value = ("first", "second")
    collaborators["CutEdge"].side_effect = lambda lip: ("edge", lip)

    feature_set(features_layout, (), SHAPE, network=network)

    collaborators["road_network"].assert_not_called()
    collaborators["cut_lips"].assert_called_once_with(
        features_layout, collaborators["pit_height_field"].return_value, network
    )
    assert (("edge", "first"), ("edge", "second")) == collaborators["FeatureSetBuilder"].call_args.args[10]


def test_feature_set_without_a_network_lays_one_out(
    features_layout: QuarryLayout, collaborators: dict[str, MagicMock]
) -> None:
    feature_set(features_layout, (), SHAPE)

    collaborators["road_network"].assert_called_once_with(features_layout)
    collaborators["cut_lips"].assert_called_once_with(
        features_layout, collaborators["pit_height_field"].return_value, collaborators["road_network"].return_value
    )


def test_feature_set_needs_a_features_section(features_layout: QuarryLayout) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        feature_set(dataclasses.replace(features_layout, features=None), (), SHAPE)

    assert "layout.features: missing" == str(error_info.value)


@pytest.mark.parametrize(
    ("spacing", "expected_spacing"),
    [(None, HEIGHT_GRID_SPACING), (COARSE_HEIGHT_SPACING, COARSE_HEIGHT_SPACING)],
)
def test_feature_set_wires_the_builder_on_the_pit_terrain(
    spacing: float | None,
    expected_spacing: float,
    features_layout: QuarryLayout,
    features: Features,
    collaborators: dict[str, MagicMock],
) -> None:
    terrain = collaborators["pit_height_field"].return_value
    lines = collaborators["NormalLines"].return_value
    areas = (area("road"),)

    result = (
        feature_set(features_layout, areas, SHAPE)
        if spacing is None
        else feature_set(features_layout, areas, SHAPE, spacing)
    )

    collaborators["pit_height_field"].assert_called_once_with(features_layout)
    collaborators["NormalLines"].assert_called_once_with(collaborators["sample_outline"].return_value)
    collaborators["NormalLineSearch"].assert_called_once_with(lines)
    collaborators["RoadPaths"].assert_called_once_with(lines)
    collaborators["FaceTopEdge"].assert_called_once_with(
        terrain,
        terrain.pit_centre,
        lines,
        collaborators["NormalLineSearch"].return_value,
        collaborators["RoadPaths"].return_value,
    )
    collaborators["GridWindows"].assert_called_once_with(SHAPE, expected_spacing)
    collaborators["MaskDistance"].assert_called_once_with(expected_spacing)
    collaborators["FeatureSetBuilder"].assert_called_once_with(
        features_layout,
        features,
        terrain,
        collaborators["GridWindows"].return_value,
        collaborators["FaceTopEdge"].return_value,
        collaborators["MaskDistance"].return_value,
        expected_spacing,
        (),
        (),
        (),
        (),
    )
    assert collaborators["FeatureSetBuilder"].return_value.build.return_value == result


def test_feature_set_gaps_the_berms_over_every_road_area(
    features_layout: QuarryLayout, collaborators: dict[str, MagicMock]
) -> None:
    first = area("first")
    second = area("second")
    first.mask[0, 0] = True
    second.mask[2, 3] = True

    feature_set(features_layout, (first, second), SHAPE)

    np.testing.assert_array_equal(
        first.mask | second.mask, collaborators["FeatureSetBuilder"].return_value.build.call_args.args[0]
    )


def test_feature_set_surveys_every_rubble_slope_on_the_pit_terrain(
    features_layout: QuarryLayout, features: Features, collaborators: dict[str, MagicMock]
) -> None:
    collaborators["RubbleSlopeSurveyor"].return_value.survey.side_effect = lambda slope: ("surveyed", slope)
    slopes = (RubbleSlope(*RUBBLE_TEST), dataclasses.replace(RubbleSlope(*RUBBLE_TEST), name="second"))

    feature_set(
        dataclasses.replace(features_layout, features=dataclasses.replace(features, rubble_slopes=slopes)), (), SHAPE
    )

    terrain = collaborators["pit_height_field"].return_value
    collaborators["ClimbLaneSurveyor"].assert_called_once_with(terrain, collaborators["NormalLines"].return_value)
    collaborators["RubbleSlopeSurveyor"].assert_called_once_with(
        terrain, collaborators["ClimbLaneSurveyor"].return_value
    )
    assert tuple(("surveyed", slope) for slope in slopes) == collaborators["FeatureSetBuilder"].call_args.args[8]


def test_apply_with_road_areas_and_a_network_builds_the_features_on_them(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    road_network = mocker.patch(f"{FEATURES}.road_network")
    road_areas = mocker.patch(f"{FEATURES}.road_areas")
    factory = mocker.patch(f"{FEATURES}.feature_set")
    network = mocker.MagicMock()
    heights = np.zeros(SHAPE)
    areas = (area("road"),)

    result = apply(heights, features_layout, areas, COARSE_HEIGHT_SPACING, network)

    road_network.assert_not_called()
    road_areas.assert_not_called()
    factory.assert_called_once_with(features_layout, areas, SHAPE, COARSE_HEIGHT_SPACING, network=network)
    factory.return_value.apply.assert_called_once_with(heights)
    assert factory.return_value.apply.return_value == result


@pytest.mark.parametrize(
    ("spacing", "expected_spacing"),
    [(None, HEIGHT_GRID_SPACING), (COARSE_HEIGHT_SPACING, COARSE_HEIGHT_SPACING)],
)
def test_apply_without_road_areas_lays_out_the_road_network(
    spacing: float | None,
    expected_spacing: float,
    features_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    network = mocker.patch(f"{FEATURES}.road_network")
    road_areas = mocker.patch(f"{FEATURES}.road_areas")
    factory = mocker.patch(f"{FEATURES}.feature_set")
    heights = np.zeros(SHAPE)

    result = apply(heights, features_layout) if spacing is None else apply(heights, features_layout, None, spacing)

    network.assert_called_once_with(features_layout)
    road_areas.assert_called_once_with(network.return_value, SHAPE, expected_spacing)
    factory.assert_called_once_with(
        features_layout, road_areas.return_value, SHAPE, expected_spacing, network=network.return_value
    )
    assert factory.return_value.apply.return_value == result


@pytest.mark.parametrize(
    ("spacing", "expected_spacing"),
    [(None, HEIGHT_GRID_SPACING), (COARSE_HEIGHT_SPACING, COARSE_HEIGHT_SPACING)],
)
def test_quarry_heights_runs_pit_roads_then_features_on_one_road_network(
    spacing: float | None,
    expected_spacing: float,
    features_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    network = mocker.patch(f"{FEATURES}.road_network")
    carved = mocker.patch(f"{FEATURES}.heights_with_roads", return_value=np.zeros(SHAPE))
    roads = (area("road"),)
    road_areas = mocker.patch(f"{FEATURES}.road_areas", return_value=roads)
    featured = FeatureResult(np.ones(SHAPE), (area("feature"),), 0.0)
    apply_features = mocker.patch(f"{FEATURES}.apply", return_value=featured)

    result = quarry_heights(features_layout) if spacing is None else quarry_heights(features_layout, spacing)

    network.assert_called_once_with(features_layout)
    carved.assert_called_once_with(features_layout, expected_spacing, network.return_value)
    road_areas.assert_called_once_with(network.return_value, SHAPE, expected_spacing)
    apply_features.assert_called_once_with(
        carved.return_value, features_layout, roads, expected_spacing, network.return_value
    )
    assert featured.heights is result.heights
    assert 0.0 == result.garden_level
    assert ["road", "feature"] == [found.name for found in result.areas]
