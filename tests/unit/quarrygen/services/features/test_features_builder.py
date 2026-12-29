import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.features.features import FeatureSetBuilder
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    EdgeNoise,
    Features,
    QuarryLayout,
)
from tests.constants.features import SAFETY_BERM_NOISE_AMPLITUDE
from tests.constants.terrain import COARSE_HEIGHT_SPACING
from tests.feature_parts import berm_gap_factors, collaborators, patched_classes, road_mask, scree_window


def builder(layout: QuarryLayout, parts: dict[str, Any], spacing: float = HEIGHT_GRID_SPACING) -> FeatureSetBuilder:
    assert layout.features is not None
    return FeatureSetBuilder(
        layout,
        layout.features,
        parts["terrain"],
        parts["windows"],
        parts["top_edge"],
        parts["distance"],
        spacing,
    )


def test_build_puts_lobe_scree_heaps_pad_safety_berm_then_outer_berm(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = patched_classes(mocker)

    result = builder(features_layout, collaborators(mocker)).build(road_mask())

    patched["FeatureSet"].assert_called_once_with((
        patched["LobeHollowFeature"].return_value,
        patched["ScreeCollapseFeature"].return_value,
        ("heap", "pick_up_heap"),
        ("heap", "north_heap"),
        patched["StartPadFeature"].return_value,
        patched["SafetyBermFeature"].return_value,
        patched["OuterBermFeature"].return_value,
    ))
    assert patched["FeatureSet"].return_value == result


def test_build_wires_the_lobe_hollow_and_the_start_pad(
    features_layout: QuarryLayout, features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    patched = patched_classes(mocker)
    parts = collaborators(mocker)

    builder(features_layout, parts, COARSE_HEIGHT_SPACING).build(road_mask())

    patched["LobeHollowFeature"].assert_called_once_with(features.lobe_hollow, parts["windows"])
    patched["StartPadFeature"].assert_called_once_with(features.start_pad, parts["windows"], COARSE_HEIGHT_SPACING)


def test_build_finds_the_scree_edge_once_and_collapses_it_to_the_face_bottom(
    features_layout: QuarryLayout, features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    patched = patched_classes(mocker)
    parts = collaborators(mocker)
    scree = features.scree_collapse

    builder(features_layout, parts, COARSE_HEIGHT_SPACING).build(road_mask())

    parts["top_edge"].section.assert_called_once_with(scree.angle_degrees, scree.face, scree.top_width)
    parts["terrain"].face_bottom.assert_called_once_with(scree.face)
    patched["ScreeCollapseFeature"].assert_called_once_with(
        scree,
        parts["top_edge"].section.return_value,
        parts["terrain"],
        parts["terrain"].face_bottom.return_value,
        parts["windows"],
        COARSE_HEIGHT_SPACING,
    )


def test_build_shares_one_rounded_ramp_across_the_heaps(
    features_layout: QuarryLayout, features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    patched = patched_classes(mocker)
    parts = collaborators(mocker)
    heaps = features.spoil_heaps

    builder(features_layout, parts).build(road_mask())

    patched["RoundedRamp"].assert_called_once_with(heaps.rounding)
    assert [
        mocker.call(heap, heaps.surface, patched["RoundedRamp"].return_value, parts["windows"]) for heap in heaps.heaps
    ] == patched["SpoilHeapFeature"].call_args_list


def test_build_gaps_the_safety_berm_over_the_roads_and_the_scree_edge(
    features_layout: QuarryLayout, features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    patched = patched_classes(mocker)
    parts = collaborators(mocker)
    berm = features.safety_berm
    section = parts["top_edge"].section.return_value
    reach = berm.width / 2.0 + abs(berm.lip_offset)
    expected = road_mask()
    expected[0:2, 1:3] = True

    builder(features_layout, parts).build(road_mask())

    parts["windows"].around.assert_called_once_with(section.polyline.return_value, reach)
    section.near.assert_called_once()
    np.testing.assert_allclose(scree_window().points, section.near.call_args.args[0])
    assert reach == section.near.call_args.args[1]
    assert mocker.call(berm.gap_taper, parts["distance"]) == patched["BermGaps"].call_args_list[0]
    patched["gaps"][0].factor.assert_called_once()
    np.testing.assert_array_equal(expected, patched["gaps"][0].factor.call_args.args[0])
    np.testing.assert_array_equal(berm_gap_factors(), patched["SafetyBermFeature"].call_args.args[4])


@pytest.mark.parametrize(("noisy", "noise"), [(False, 0.0), (True, SAFETY_BERM_NOISE_AMPLITUDE)])
def test_build_reaches_the_safety_berm_past_its_offset_the_edge_noise_and_a_cell(
    noisy: bool,
    noise: float,
    features_layout: QuarryLayout,
    features: Features,
    edge_noise: EdgeNoise,
    mocker: pytest_mock.MockerFixture,
) -> None:
    patched = patched_classes(mocker)
    parts = collaborators(mocker)
    layout = dataclasses.replace(features_layout, edge_noise=edge_noise if noisy else None)
    berm = features.safety_berm

    builder(layout, parts, COARSE_HEIGHT_SPACING).build(road_mask())

    patched["sample_outline"].assert_called_once_with(layout.outline)
    berm_args = patched["SafetyBermFeature"].call_args.args
    assert (berm, parts["terrain"], patched["sample_outline"].return_value, parts["windows"]) == (
        berm_args[0],
        berm_args[1],
        berm_args[2],
        berm_args[6],
    )
    assert berm.width / 2.0 + abs(berm.rim_offset) + noise + COARSE_HEIGHT_SPACING == pytest.approx(berm_args[3])


def test_build_gaps_the_outer_berm_over_the_roads_only(
    features_layout: QuarryLayout, features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    patched = patched_classes(mocker)
    parts = collaborators(mocker)
    outer = features.outer_berm
    map_size = features_layout.map_size

    builder(features_layout, parts, COARSE_HEIGHT_SPACING).build(road_mask())

    assert mocker.call(outer.gap_taper, parts["distance"]) == patched["BermGaps"].call_args_list[1]
    patched["gaps"][1].factor.assert_called_once()
    np.testing.assert_array_equal(road_mask(), patched["gaps"][1].factor.call_args.args[0])
    patched["vertex_grid"].assert_called_once_with(map_size.width, map_size.depth, COARSE_HEIGHT_SPACING)
    patched["OuterBermFeature"].assert_called_once_with(
        outer,
        features_layout.playable_bounds,
        patched["vertex_grid"].return_value,
        patched["gaps"][1].factor.return_value,
    )


def test_build_needs_the_playable_bounds_for_the_outer_berm(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched_classes(mocker)
    layout = dataclasses.replace(features_layout, playable_bounds=None)

    with pytest.raises(LayoutFormatError, match=r"^layout\.map\.playable_bounds: missing$"):
        builder(layout, collaborators(mocker), COARSE_HEIGHT_SPACING).build(road_mask())


def test_build_puts_the_rock_garden_straight_after_the_start_pad(
    features_layout: QuarryLayout, features: Features, mocker: pytest_mock.MockerFixture
) -> None:
    patched = patched_classes(mocker)
    garden_feature = mocker.patch("quarrygen.services.features.features.RockGardenFeature")
    parts = collaborators(mocker)
    garden = mocker.MagicMock()
    layout = dataclasses.replace(features_layout, features=dataclasses.replace(features, rock_garden=garden))

    builder(layout, parts, COARSE_HEIGHT_SPACING).build(road_mask())

    garden_feature.assert_called_once_with(garden, parts["terrain"], parts["windows"], COARSE_HEIGHT_SPACING)
    built = patched["FeatureSet"].call_args.args[0]
    assert built[built.index(patched["StartPadFeature"].return_value) + 1] is garden_feature.return_value
