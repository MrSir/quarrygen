import dataclasses
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import FeatureSet, FeatureSetBuilder, apply, feature_set, quarry_heights
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Climbs,
    EdgeNoise,
    Features,
    PlayableBounds,
    QuarryLayout,
    Roads,
    Terrace,
)
from quarrygen.services.roads.road_carver import GridWindow
from quarrygen.services.roads.road_footprint import SurfaceArea
from tests.constants import COARSE_HEIGHT_SPACING, LANE_BLENDS, ROAD_SURFACES, SAFETY_BERM_NOISE_AMPLITUDE

FEATURES = "quarrygen.services.features.features"
SHAPE = (3, 4)
FEATURE_CLASSES = (
    "LobeHollowFeature",
    "ScreeCollapseFeature",
    "SpoilHeapFeature",
    "StartPadFeature",
    "SafetyBermFeature",
    "OuterBermFeature",
    "BermGaps",
    "RoundedRamp",
    "sample_outline",
    "vertex_grid",
    "FeatureSet",
)


@pytest.fixture
def features_layout(
    quarry_layout: QuarryLayout, terrace: Terrace, roads: Roads, features: Features, playable_bounds: PlayableBounds
) -> QuarryLayout:
    return dataclasses.replace(
        quarry_layout, terrace=terrace, roads=roads, features=features, playable_bounds=playable_bounds
    )


def road_mask() -> Any:
    mask = np.zeros(SHAPE, dtype=np.bool_)
    mask[2, 3] = True
    return mask


def scree_window() -> GridWindow:
    return GridWindow(slice(0, 2), slice(1, 3), np.zeros((2, 2, 2)))


def patched_classes(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    patched: dict[str, Any] = {name: mocker.patch(f"{FEATURES}.{name}") for name in FEATURE_CLASSES}
    patched["SpoilHeapFeature"].side_effect = lambda heap, *_: ("heap", heap.name)
    patched["gaps"] = [mocker.MagicMock(), mocker.MagicMock()]
    patched["BermGaps"].side_effect = patched["gaps"]
    return patched


def collaborators(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    parts = {name: mocker.MagicMock() for name in ("terrain", "windows", "top_edge", "distance")}
    parts["windows"].around.return_value = scree_window()
    parts["top_edge"].section.return_value.near.return_value = np.ones((2, 2), dtype=np.bool_)
    return parts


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


def test_feature_set_apply_without_features_keeps_the_heights() -> None:
    heights = np.ones(SHAPE)

    result = FeatureSet(()).apply(heights)

    assert (heights, ()) == (result.heights, result.areas)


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
    assert patched["gaps"][0].factor.return_value == patched["SafetyBermFeature"].call_args.args[4]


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
        berm_args[5],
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


def lane_geometries(mocker: pytest_mock.MockerFixture) -> tuple[Any, ...]:
    lanes = (mocker.MagicMock(), mocker.MagicMock())
    for blend, lane in zip(LANE_BLENDS, lanes, strict=True):
        lane.lane.blend = blend
    return lanes


def lane_builder(layout: QuarryLayout, parts: dict[str, Any], lanes: tuple[Any, ...]) -> FeatureSetBuilder:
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
    )


def lane_classes(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    patched = patched_classes(mocker)
    patched["gaps"] = [mocker.MagicMock() for _ in range(4)]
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
    assert patched["gaps"][0].factor.return_value == patched["SafetyBermFeature"].call_args.args[4]


def test_feature_set_passes_given_lanes_without_surveying(
    features_layout: QuarryLayout, climbs: Climbs, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{FEATURES}.{name}")
        for name in (
            "pit_height_field",
            "sample_outline",
            "NormalLines",
            "FaceTopEdge",
            "FeatureSetBuilder",
            "climb_lanes",
        )
    }
    lanes = (mocker.MagicMock(),)

    feature_set(dataclasses.replace(features_layout, climbs=climbs), (), SHAPE, HEIGHT_GRID_SPACING, lanes)

    patched["climb_lanes"].assert_not_called()
    assert lanes == patched["FeatureSetBuilder"].call_args.args[7]


def test_feature_set_surveys_the_lanes_of_a_layout_with_climbs(
    features_layout: QuarryLayout, climbs: Climbs, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{FEATURES}.{name}")
        for name in (
            "pit_height_field",
            "sample_outline",
            "NormalLines",
            "FaceTopEdge",
            "FeatureSetBuilder",
            "climb_lanes",
        )
    }
    layout = dataclasses.replace(features_layout, climbs=climbs)

    feature_set(layout, (), SHAPE)

    patched["climb_lanes"].assert_called_once_with(layout)
    assert patched["climb_lanes"].return_value == patched["FeatureSetBuilder"].call_args.args[7]


def test_feature_set_without_climbs_builds_no_lanes(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{FEATURES}.{name}")
        for name in (
            "pit_height_field",
            "sample_outline",
            "NormalLines",
            "FaceTopEdge",
            "FeatureSetBuilder",
            "climb_lanes",
        )
    }

    feature_set(features_layout, (), SHAPE)

    patched["climb_lanes"].assert_not_called()
    assert () == patched["FeatureSetBuilder"].call_args.args[7]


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
    mocker: pytest_mock.MockerFixture,
) -> None:
    patched = {
        name: mocker.patch(f"{FEATURES}.{name}")
        for name in (
            "pit_height_field",
            "sample_outline",
            "NormalLines",
            "NormalLineSearch",
            "RoadPaths",
            "FaceTopEdge",
            "GridWindows",
            "MaskDistance",
            "FeatureSetBuilder",
        )
    }
    terrain = patched["pit_height_field"].return_value
    lines = patched["NormalLines"].return_value
    areas = (area("road"),)

    result = (
        feature_set(features_layout, areas, SHAPE)
        if spacing is None
        else feature_set(features_layout, areas, SHAPE, spacing)
    )

    patched["pit_height_field"].assert_called_once_with(features_layout)
    patched["NormalLines"].assert_called_once_with(patched["sample_outline"].return_value)
    patched["NormalLineSearch"].assert_called_once_with(lines)
    patched["RoadPaths"].assert_called_once_with(lines)
    patched["FaceTopEdge"].assert_called_once_with(
        terrain,
        terrain.pit_centre,
        lines,
        patched["NormalLineSearch"].return_value,
        patched["RoadPaths"].return_value,
    )
    patched["GridWindows"].assert_called_once_with(SHAPE, expected_spacing)
    patched["MaskDistance"].assert_called_once_with(expected_spacing)
    patched["FeatureSetBuilder"].assert_called_once_with(
        features_layout,
        features,
        terrain,
        patched["GridWindows"].return_value,
        patched["FaceTopEdge"].return_value,
        patched["MaskDistance"].return_value,
        expected_spacing,
        (),
    )
    assert patched["FeatureSetBuilder"].return_value.build.return_value == result


def test_feature_set_gaps_the_berms_over_every_road_area(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    patched = {
        name: mocker.patch(f"{FEATURES}.{name}")
        for name in ("pit_height_field", "sample_outline", "NormalLines", "FaceTopEdge", "FeatureSetBuilder")
    }
    first = area("first")
    second = area("second")
    first.mask[0, 0] = True
    second.mask[2, 3] = True

    feature_set(features_layout, (first, second), SHAPE)

    np.testing.assert_array_equal(
        first.mask | second.mask, patched["FeatureSetBuilder"].return_value.build.call_args.args[0]
    )


def test_apply_with_road_areas_builds_the_features_on_them(
    features_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    network = mocker.patch(f"{FEATURES}.road_network")
    factory = mocker.patch(f"{FEATURES}.feature_set")
    heights = np.zeros(SHAPE)
    areas = (area("road"),)

    result = apply(heights, features_layout, areas, COARSE_HEIGHT_SPACING)

    network.assert_not_called()
    factory.assert_called_once_with(features_layout, areas, SHAPE, COARSE_HEIGHT_SPACING)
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
    factory.assert_called_once_with(features_layout, road_areas.return_value, SHAPE, expected_spacing)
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
    featured = FeatureResult(np.ones(SHAPE), (area("feature"),))
    apply_features = mocker.patch(f"{FEATURES}.apply", return_value=featured)

    result = quarry_heights(features_layout) if spacing is None else quarry_heights(features_layout, spacing)

    network.assert_called_once_with(features_layout)
    carved.assert_called_once_with(features_layout, expected_spacing, network.return_value)
    road_areas.assert_called_once_with(network.return_value, SHAPE, expected_spacing)
    apply_features.assert_called_once_with(carved.return_value, features_layout, roads, expected_spacing)
    assert featured.heights is result.heights
    assert ["road", "feature"] == [found.name for found in result.areas]
