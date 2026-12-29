from typing import Any

import numpy as np
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.features.features import FeatureSetBuilder
from quarrygen.services.layout.quarry_layout import (
    Features,
    QuarryLayout,
)
from tests.constants.build import SHAPE
from tests.constants.climbs import LANE_BLENDS
from tests.constants.features import FEATURES
from tests.feature_parts import berm_gap_factors, collaborators, patched_classes, road_mask


def lane_geometries(mocker: pytest_mock.MockerFixture) -> tuple[Any, ...]:
    lanes = (mocker.MagicMock(), mocker.MagicMock())
    for blend, lane in zip(LANE_BLENDS, lanes, strict=True):
        lane.lane.blend = blend
    return lanes


def lane_builder(
    layout: QuarryLayout, parts: dict[str, Any], lanes: tuple[Any, ...], rubble_slopes: tuple[Any, ...] = ()
) -> FeatureSetBuilder:
    assert layout.features is not None
    return FeatureSetBuilder(
        layout,
        layout.features,
        parts["terrain"],
        parts["windows"],
        parts["top_edge"],
        parts["distance"],
        HEIGHT_GRID_SPACING,
        lanes,
        rubble_slopes,
    )


def lane_classes(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    patched = patched_classes(mocker)
    patched["gaps"] = [mocker.MagicMock() for _ in range(4)]
    patched["gaps"][0].factor.return_value = berm_gap_factors()
    patched["BermGaps"].side_effect = patched["gaps"]
    patched["ClimbLaneFeature"] = mocker.patch(f"{FEATURES}.ClimbLaneFeature")
    patched["lane_features"] = [mocker.MagicMock(), mocker.MagicMock()]
    for lane in patched["lane_features"]:
        lane.gap_mask.return_value = np.zeros(SHAPE, dtype=np.bool_)
    patched["ClimbLaneFeature"].side_effect = patched["lane_features"]
    return patched


def test_build_puts_the_climb_lanes_after_the_start_pad_and_before_the_safety_berm(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = lane_classes(mocker)

    lane_builder(features_layout, collaborators(mocker), lane_geometries(mocker)).build(road_mask())

    patched["FeatureSet"].assert_called_once_with((
        patched["LobeHollowFeature"].return_value,
        patched["ScreeCollapseFeature"].return_value,
        ("heap", "pick_up_heap"),
        ("heap", "north_heap"),
        patched["StartPadFeature"].return_value,
        *patched["lane_features"],
        patched["SafetyBermFeature"].return_value,
        patched["OuterBermFeature"].return_value,
    ))


def test_build_blends_each_climb_lane_back_to_the_roads_over_its_own_blend(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = lane_classes(mocker)
    parts = collaborators(mocker)
    lanes = lane_geometries(mocker)
    distances = [mocker.MagicMock(), mocker.MagicMock()]
    parts["distance"].evaluate.side_effect = distances

    lane_builder(features_layout, parts, lanes).build(road_mask())

    assert list(LANE_BLENDS) == [call.args[1] for call in parts["distance"].evaluate.call_args_list]
    for call in parts["distance"].evaluate.call_args_list:
        np.testing.assert_array_equal(road_mask(), call.args[0])
    assert [
        mocker.call(lane, distance, parts["windows"]) for lane, distance in zip(lanes, distances, strict=True)
    ] == patched["ClimbLaneFeature"].call_args_list


def test_build_blends_the_climb_lanes_without_berm_gaps(
    features_layout: QuarryLayout, features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    patched = lane_classes(mocker)
    parts = collaborators(mocker)

    lane_builder(features_layout, parts, lane_geometries(mocker)).build(road_mask())

    assert [
        mocker.call(features.safety_berm.gap_taper, parts["distance"]),
        mocker.call(features.outer_berm.gap_taper, parts["distance"]),
    ] == patched["BermGaps"].call_args_list


def test_build_gaps_the_safety_berm_over_every_climb_lane(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = lane_classes(mocker)
    parts = collaborators(mocker)
    first = np.zeros(SHAPE, dtype=np.bool_)
    first[0, 0] = True
    second = np.zeros(SHAPE, dtype=np.bool_)
    second[1, 3] = True
    patched["lane_features"][0].gap_mask.return_value = first
    patched["lane_features"][1].gap_mask.return_value = second
    expected = road_mask() | first | second
    expected[0:2, 1:3] = True

    lane_builder(features_layout, parts, lane_geometries(mocker)).build(road_mask())

    for lane in patched["lane_features"]:
        lane.gap_mask.assert_called_once_with(SHAPE)
    np.testing.assert_array_equal(expected, patched["gaps"][0].factor.call_args.args[0])
    np.testing.assert_array_equal(road_mask(), patched["gaps"][1].factor.call_args.args[0])
    np.testing.assert_array_equal(berm_gap_factors(), patched["SafetyBermFeature"].call_args.args[4])


def test_build_puts_the_rubble_slopes_before_the_climb_lanes_and_gaps_only_the_safety_berm_over_them(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = lane_classes(mocker)
    parts = collaborators(mocker)
    gap = np.zeros(SHAPE, dtype=np.bool_)
    gap[2, 0] = True
    rubble_class = mocker.patch(f"{FEATURES}.RubbleSlopeFeature")
    rubble_class.return_value.gap_mask.return_value = gap
    geometry = mocker.MagicMock()

    lane_builder(features_layout, parts, lane_geometries(mocker), (geometry,)).build(road_mask())

    features = patched["FeatureSet"].call_args.args[0]
    rubble_class.assert_called_once_with(geometry, parts["windows"])
    assert (rubble_class.return_value, *patched["lane_features"]) == features[5:8]
    assert bool(np.all(patched["gaps"][0].factor.call_args.args[0][gap])) is True
    np.testing.assert_array_equal(road_mask(), patched["gaps"][1].factor.call_args.args[0])
