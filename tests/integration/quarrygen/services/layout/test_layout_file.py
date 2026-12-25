import json
from pathlib import Path

import pytest

from quarrygen.constants import LAYOUT_FORMAT_VERSION, LAYOUT_FORMAT_VERSION_KEY
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.layout_file import load_layout, save_layout
from quarrygen.services.layout.quarry_layout import (
    Anchors,
    Climbs,
    EdgeNoise,
    EntranceRoad,
    Features,
    Forest,
    Hillside,
    MapSize,
    NoiseLayer,
    Ramp,
    RimRoad,
    Roads,
    RoadSurfaces,
    ShelfLoop,
    ShelfWidth,
    Shoulder,
    Surfaces,
    Terrace,
    WideSpot,
)
from tests.constants.layout import (
    CIRCLE_CONTROL_POINT_COUNT,
    CIRCLE_MAP_SIZE,
    ROUNDED_RECTANGLE_CONTROL_POINT_COUNT,
    SAVED_LAYOUT_FILE,
)
from tests.constants.roads import (
    ENTRANCE_RAMP,
    ENTRANCE_ROAD_POINTS,
    ENTRANCE_ROAD_WIDTH,
    FLOOR_RAMP,
    RIM_ROAD,
    ROAD_CROSSFALL,
    ROAD_LINK_LENGTH,
    ROAD_SHOULDER,
    ROAD_SMOOTHING_LENGTH,
    ROAD_SURFACES,
    ROADS_SHELF_MAX_WIDTH,
    ROADS_SHELF_MIN_WIDTH,
    SHELF_LOOP_WIDTH,
)
from tests.constants.terrain import (
    DISTANCE_NOISE,
    FACE_NOISE,
    HILLSIDE_GRADE,
    HILLSIDE_UPHILL_DIRECTION,
    SHELF_MAX_WIDTH,
    SHELF_MIN_WIDTH,
    TERRACE_BENCH_HEIGHTS,
    TERRACE_FACE_ROUNDING,
    TERRACE_FACE_SLOPE,
    TERRACE_FLOOR_HEIGHT,
    WIDE_SPOTS,
)


def test_load_layout_reads_the_circle_fixture(circle_layout_path: Path) -> None:
    layout = load_layout(circle_layout_path)

    assert MapSize(*CIRCLE_MAP_SIZE) == layout.map_size
    assert CIRCLE_CONTROL_POINT_COUNT == len(layout.outline)


def test_load_layout_reads_the_rounded_rectangle_fixture(rounded_rectangle_layout_path: Path) -> None:
    assert ROUNDED_RECTANGLE_CONTROL_POINT_COUNT == len(load_layout(rounded_rectangle_layout_path).outline)


@pytest.mark.parametrize(
    "fixture_name",
    ["circle_layout_path", "rounded_rectangle_layout_path", "terraced_circle_layout_path"],
)
def test_save_layout_then_load_layout_round_trips(
    fixture_name: str,
    tmp_path: Path,
    request: pytest.FixtureRequest,
) -> None:
    original = load_layout(request.getfixturevalue(fixture_name))
    path = tmp_path / SAVED_LAYOUT_FILE

    save_layout(original, path)

    assert original == load_layout(path)


def test_save_layout_writes_the_current_format_version(circle_layout_path: Path, tmp_path: Path) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE

    save_layout(load_layout(circle_layout_path), path)

    assert LAYOUT_FORMAT_VERSION == json.loads(path.read_text(encoding="utf-8"))[LAYOUT_FORMAT_VERSION_KEY]


def test_load_layout_rejects_a_newer_format_version(circle_layout_path: Path, tmp_path: Path) -> None:
    data = json.loads(circle_layout_path.read_text(encoding="utf-8"))
    data[LAYOUT_FORMAT_VERSION_KEY] = LAYOUT_FORMAT_VERSION + 1
    path = tmp_path / SAVED_LAYOUT_FILE
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(LayoutFormatError) as error_info:
        load_layout(path)

    assert f"layout.{LAYOUT_FORMAT_VERSION_KEY}" == error_info.value.field_path
    assert f"format version {LAYOUT_FORMAT_VERSION + 1} is newer" in str(error_info.value)
    assert "update quarrygen" in str(error_info.value)


def test_load_layout_reads_the_terraced_circle_terrace(terraced_circle_layout_path: Path) -> None:
    expected = Terrace(
        TERRACE_FLOOR_HEIGHT,
        TERRACE_BENCH_HEIGHTS,
        TERRACE_FACE_SLOPE,
        TERRACE_FACE_ROUNDING,
        ShelfWidth(SHELF_MIN_WIDTH, SHELF_MAX_WIDTH, tuple(WideSpot(*spot) for spot in WIDE_SPOTS)),
    )

    assert expected == load_layout(terraced_circle_layout_path).terrace


def test_load_layout_reads_the_terraced_circle_hillside(terraced_circle_layout_path: Path) -> None:
    assert Hillside(HILLSIDE_GRADE, HILLSIDE_UPHILL_DIRECTION) == load_layout(terraced_circle_layout_path).hillside


def test_load_layout_reads_the_terraced_circle_edge_noise(terraced_circle_layout_path: Path) -> None:
    expected = EdgeNoise(NoiseLayer(*DISTANCE_NOISE), NoiseLayer(*FACE_NOISE))

    assert expected == load_layout(terraced_circle_layout_path).edge_noise


def test_load_layout_leaves_the_outline_only_fixture_without_sections(circle_layout_path: Path) -> None:
    layout = load_layout(circle_layout_path)

    assert (None, None, None) == (layout.terrace, layout.hillside, layout.edge_noise)


def test_save_layout_keeps_the_terraced_circle_file_unchanged(
    terraced_circle_layout_path: Path, tmp_path: Path
) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE

    save_layout(load_layout(terraced_circle_layout_path), path)

    assert json.loads(terraced_circle_layout_path.read_text(encoding="utf-8")) == json.loads(
        path.read_text(encoding="utf-8")
    )


def test_load_layout_leaves_the_terraced_circle_without_roads(terraced_circle_layout_path: Path) -> None:
    assert load_layout(terraced_circle_layout_path).roads is None


def test_load_layout_reads_the_roads_fixture_roads(roads_layout_path: Path) -> None:
    expected = Roads(
        RoadSurfaces(*ROAD_SURFACES),
        ROAD_CROSSFALL,
        Shoulder(*ROAD_SHOULDER),
        ROAD_SMOOTHING_LENGTH,
        ROAD_LINK_LENGTH,
        RimRoad(*RIM_ROAD),
        EntranceRoad(ENTRANCE_ROAD_WIDTH, ENTRANCE_ROAD_POINTS),
        ShelfLoop(SHELF_LOOP_WIDTH),
        Ramp(*ENTRANCE_RAMP),
        Ramp(*FLOOR_RAMP),
    )

    assert expected == load_layout(roads_layout_path).roads


def test_load_layout_reads_the_roads_fixture_wider_shelf(roads_layout_path: Path) -> None:
    terrace = load_layout(roads_layout_path).terrace
    assert terrace is not None

    assert (ROADS_SHELF_MIN_WIDTH, ROADS_SHELF_MAX_WIDTH) == (
        terrace.shelf_width.min_width,
        terrace.shelf_width.max_width,
    )


def test_save_layout_keeps_the_roads_fixture_unchanged(roads_layout_path: Path, tmp_path: Path) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE

    save_layout(load_layout(roads_layout_path), path)

    assert json.loads(roads_layout_path.read_text(encoding="utf-8")) == json.loads(path.read_text(encoding="utf-8"))


def test_load_layout_leaves_the_roads_fixture_without_features(roads_layout_path: Path) -> None:
    assert load_layout(roads_layout_path).features is None


def test_load_layout_reads_the_features_fixture_features(features_layout_path: Path, features: Features) -> None:
    assert features == load_layout(features_layout_path).features


def test_load_layout_reads_the_features_fixture_roads_and_terrace(
    features_layout_path: Path, roads_layout_path: Path
) -> None:
    with_features = load_layout(features_layout_path)
    with_roads = load_layout(roads_layout_path)

    assert (with_roads.terrace, with_roads.roads) == (with_features.terrace, with_features.roads)


def test_save_layout_keeps_the_features_fixture_unchanged(features_layout_path: Path, tmp_path: Path) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE

    save_layout(load_layout(features_layout_path), path)

    assert json.loads(features_layout_path.read_text(encoding="utf-8")) == json.loads(path.read_text(encoding="utf-8"))


def test_load_layout_leaves_the_features_fixture_without_build_sections(features_layout_path: Path) -> None:
    layout = load_layout(features_layout_path)

    assert (None, None, None, None) == (layout.climbs, layout.surfaces, layout.forest, layout.anchors)


def test_load_layout_reads_the_build_fixture_sections(
    build_layout_path: Path, climbs: Climbs, surfaces: Surfaces, forest: Forest, anchors: Anchors
) -> None:
    layout = load_layout(build_layout_path)

    assert (climbs, surfaces, forest, anchors) == (layout.climbs, layout.surfaces, layout.forest, layout.anchors)


def test_load_layout_reads_the_build_fixture_on_the_features_fixture(
    build_layout_path: Path, features_layout_path: Path
) -> None:
    with_build = load_layout(build_layout_path)
    with_features = load_layout(features_layout_path)

    assert with_features.features == with_build.features
    assert with_features.roads == with_build.roads


def test_save_layout_keeps_the_build_fixture_unchanged(build_layout_path: Path, tmp_path: Path) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE

    save_layout(load_layout(build_layout_path), path)

    assert json.loads(build_layout_path.read_text(encoding="utf-8")) == json.loads(path.read_text(encoding="utf-8"))
