import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest
import pytest_mock

from quarrygen.constants import LAYOUT_FORMAT_VERSION, LAYOUT_MIN_FORMAT_VERSION
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.layout_file import LayoutReader, LayoutWriter, load_layout, save_layout
from quarrygen.services.layout.quarry_layout import (
    Anchors,
    Climbs,
    EdgeNoise,
    Features,
    Forest,
    Hillside,
    PlayableBounds,
    QuarryLayout,
    Roads,
    Surfaces,
    Terrace,
)
from tests.constants.layout import SAVED_LAYOUT_FILE, UNIT_SQUARE_BOUNDS

LAYOUT_FILE = "quarrygen.services.layout.layout_file"


def test_read(layout_data: dict[str, Any], quarry_layout: QuarryLayout) -> None:
    assert quarry_layout == LayoutReader().read(layout_data)


@pytest.mark.parametrize(
    ("version", "message"),
    [
        (
            LAYOUT_FORMAT_VERSION + 1,
            f"layout.format_version: format version {LAYOUT_FORMAT_VERSION + 1} is newer than this quarrygen "
            f"supports ({LAYOUT_FORMAT_VERSION}); update quarrygen",
        ),
        (0, "layout.format_version: must be at least 1, is 0"),
        ("1", "layout.format_version: must be a whole number"),
    ],
)
def test_read_rejects_bad_format_versions(version: Any, message: str, layout_data: dict[str, Any]) -> None:
    layout_data["format_version"] = version

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert message == str(error_info.value)


@pytest.mark.parametrize("key", ["format_version", "map", "outline"])
def test_read_rejects_missing_sections(key: str, layout_data: dict[str, Any]) -> None:
    del layout_data[key]

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert f"layout.{key}" == error_info.value.field_path


def test_read_rejects_non_object_root() -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read([])

    assert "layout: must be an object" == str(error_info.value)


def test_read_rejects_bad_map_size(layout_data: dict[str, Any]) -> None:
    layout_data["map"]["size"] = [0.0, 1000.0]

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert "layout.map.size" == error_info.value.field_path


def test_read_leaves_the_playable_bounds_empty_when_the_map_has_none(layout_data: dict[str, Any]) -> None:
    assert LayoutReader().read(layout_data).playable_bounds is None


def test_read_reads_the_playable_bounds_from_the_map(
    layout_data: dict[str, Any], playable_bounds: PlayableBounds
) -> None:
    layout_data["map"]["playable_bounds"] = list(UNIT_SQUARE_BOUNDS)

    assert playable_bounds == LayoutReader().read(layout_data).playable_bounds


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ([1.0, 2.0, 3.0], "must hold 4 numbers, holds 3"),
        ([1.0, 2.0, 3.0, 4.0, 5.0], "must hold 4 numbers, holds 5"),
        ("bounds", "must be a list"),
        ([1.0, 2.0, "x", 4.0], "[2]: must be a number"),
        ([1.0, 2.0, float("nan"), 4.0], "[2]: must be finite"),
        ([1.0, 2.0, float("inf"), 4.0], "[2]: must be finite"),
        ([100.0, 2.0, 100.0, 4.0], "must be ordered [x_min, y_min, x_max, y_max], is [100.0, 2.0, 100.0, 4.0]"),
        ([200.0, 2.0, 100.0, 4.0], "must be ordered [x_min, y_min, x_max, y_max], is [200.0, 2.0, 100.0, 4.0]"),
        ([1.0, 40.0, 100.0, 4.0], "must be ordered [x_min, y_min, x_max, y_max], is [1.0, 40.0, 100.0, 4.0]"),
        ([-1.0, 2.0, 100.0, 400.0], "must lie inside the map"),
        ([1.0, -2.0, 100.0, 400.0], "must lie inside the map"),
        ([1.0, 2.0, 1000.5, 400.0], "must lie inside the map"),
        ([1.0, 2.0, 100.0, 1000.5], "must lie inside the map"),
    ],
)
def test_read_rejects_bad_playable_bounds(value: Any, message: str, layout_data: dict[str, Any]) -> None:
    layout_data["map"]["playable_bounds"] = value

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert "layout.map.playable_bounds" in str(error_info.value)
    assert message in str(error_info.value)


@pytest.mark.parametrize("value", [[0.0, 0.0, 1000.0, 1000.0], [1, 2, 3, 4]])
def test_read_accepts_bounds_on_the_map_edge_and_whole_numbers(value: list[float], layout_data: dict[str, Any]) -> None:
    layout_data["map"]["playable_bounds"] = value

    assert PlayableBounds(*value) == LayoutReader().read(layout_data).playable_bounds


def test_read_rejects_too_few_outline_points(layout_data: dict[str, Any]) -> None:
    layout_data["outline"]["points"] = layout_data["outline"]["points"][:2]

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert "layout.outline.points: needs at least 3 points, has 2" == str(error_info.value)


@pytest.mark.parametrize(
    ("point", "message"),
    [
        ([1000.5, 100.0], "layout.outline.points[1]: [1000.5, 100.0] is outside the map (0..1000.0, 0..1000.0)"),
        ([900.0, -1.0], "layout.outline.points[1]: [900.0, -1.0] is outside the map (0..1000.0, 0..1000.0)"),
    ],
)
def test_read_rejects_points_outside_the_map(point: list[float], message: str, layout_data: dict[str, Any]) -> None:
    layout_data["outline"]["points"][1] = point

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert message == str(error_info.value)


@pytest.mark.parametrize("repeated_index", [1, 3])
def test_read_rejects_points_repeating_the_next_point(repeated_index: int, layout_data: dict[str, Any]) -> None:
    points = layout_data["outline"]["points"]
    points[repeated_index] = list(points[(repeated_index + 1) % len(points)])

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert f"layout.outline.points[{repeated_index}]: repeats the next point" == str(error_info.value)


def test_read_file(tmp_path: Path, layout_data: dict[str, Any], mocker: pytest_mock.MockerFixture) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE
    path.write_text(json.dumps(layout_data), encoding="utf-8")
    read = mocker.patch(f"{LAYOUT_FILE}.LayoutReader.read")

    result = LayoutReader().read_file(path)

    read.assert_called_once_with(layout_data)
    assert read.return_value == result


def test_read_file_rejects_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE
    path.write_text("{ not json", encoding="utf-8")

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read_file(path)

    assert str(path) == error_info.value.field_path
    assert "is not valid JSON" in str(error_info.value)


def test_read_file_raises_for_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        LayoutReader().read_file(tmp_path / SAVED_LAYOUT_FILE)


def test_write(layout_data: dict[str, Any], quarry_layout: QuarryLayout) -> None:
    assert layout_data == LayoutWriter().write(quarry_layout)


def test_write_puts_the_playable_bounds_in_the_map_section(
    layout_data: dict[str, Any], quarry_layout: QuarryLayout, playable_bounds: PlayableBounds
) -> None:
    layout_data["map"]["playable_bounds"] = list(UNIT_SQUARE_BOUNDS)
    layout = dataclasses.replace(quarry_layout, playable_bounds=playable_bounds)

    assert layout_data == LayoutWriter().write(layout)


def test_write_then_read_round_trips_the_playable_bounds(
    quarry_layout: QuarryLayout, playable_bounds: PlayableBounds
) -> None:
    layout = dataclasses.replace(quarry_layout, playable_bounds=playable_bounds)

    assert layout == LayoutReader().read(LayoutWriter().write(layout))


def test_write_file(tmp_path: Path, quarry_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE
    write = mocker.patch(f"{LAYOUT_FILE}.LayoutWriter.write", return_value={"a": [1, 2]})

    LayoutWriter().write_file(quarry_layout, path)

    write.assert_called_once_with(quarry_layout)
    assert b'{\n  "a": [\n    1,\n    2\n  ]\n}\n' == path.read_bytes()


def test_load_layout(tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    reader_class = mocker.patch(f"{LAYOUT_FILE}.LayoutReader")

    result = load_layout(tmp_path)

    reader_class.return_value.read_file.assert_called_once_with(tmp_path)
    assert reader_class.return_value.read_file.return_value == result


def test_save_layout(tmp_path: Path, quarry_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    writer_class = mocker.patch(f"{LAYOUT_FILE}.LayoutWriter")

    save_layout(quarry_layout, tmp_path)

    writer_class.return_value.write_file.assert_called_once_with(quarry_layout, tmp_path)


SECTIONS = [
    "terrace",
    "hillside",
    "edge_noise",
    "roads",
    "features",
    "climbs",
    "surfaces",
    "forest",
    "anchors",
    "rocks",
    "walls",
]


def section_readers(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    return {f"{key}_reader": mocker.MagicMock() for key in SECTIONS}


def section_writers(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    return {f"{key}_writer": mocker.MagicMock() for key in SECTIONS}


@pytest.mark.parametrize("key", SECTIONS)
def test_read_passes_a_present_section_to_its_reader(
    key: str,
    layout_data: dict[str, Any],
    mocker: pytest_mock.MockerFixture,
) -> None:
    readers = section_readers(mocker)
    layout_data[key] = {"value": 1}

    layout = LayoutReader(**readers).read(layout_data)

    reader = readers[f"{key}_reader"]
    reader.read.assert_called_once()
    assert (f"layout.{key}", 1) == (reader.read.call_args.args[0].path, reader.read.call_args.args[0].integer("value"))
    assert reader.read.return_value == getattr(layout, key)


@pytest.mark.parametrize("key", SECTIONS)
def test_read_leaves_an_absent_section_empty(
    key: str,
    layout_data: dict[str, Any],
    mocker: pytest_mock.MockerFixture,
) -> None:
    readers = section_readers(mocker)

    layout = LayoutReader(**readers).read(layout_data)

    readers[f"{key}_reader"].read.assert_not_called()
    assert getattr(layout, key) is None


@pytest.mark.parametrize("key", SECTIONS)
def test_read_rejects_a_section_that_is_not_an_object(key: str, layout_data: dict[str, Any]) -> None:
    layout_data[key] = []

    with pytest.raises(LayoutFormatError) as error_info:
        LayoutReader().read(layout_data)

    assert f"layout.{key}: must be an object" == str(error_info.value)


def test_read_with_every_section(
    layout_data: dict[str, Any],
    quarry_layout: QuarryLayout,
    terrace_data: dict[str, Any],
    terrace: Terrace,
    hillside_data: dict[str, Any],
    hillside: Hillside,
    edge_noise_data: dict[str, Any],
    edge_noise: EdgeNoise,
    roads_data: dict[str, Any],
    roads: Roads,
    features_data: dict[str, Any],
    features: Features,
    climbs_data: dict[str, Any],
    climbs: Climbs,
    surfaces_data: dict[str, Any],
    surfaces: Surfaces,
    forest_data: dict[str, Any],
    forest: Forest,
    anchors_data: dict[str, Any],
    anchors: Anchors,
) -> None:
    layout_data.update(
        terrace=terrace_data,
        hillside=hillside_data,
        edge_noise=edge_noise_data,
        roads=roads_data,
        features=features_data,
        climbs=climbs_data,
        surfaces=surfaces_data,
        forest=forest_data,
        anchors=anchors_data,
    )
    expected = dataclasses.replace(
        quarry_layout,
        terrace=terrace,
        hillside=hillside,
        edge_noise=edge_noise,
        roads=roads,
        features=features,
        climbs=climbs,
        surfaces=surfaces,
        forest=forest,
        anchors=anchors,
    )

    assert expected == LayoutReader().read(layout_data)


@pytest.mark.parametrize("key", SECTIONS)
def test_write_passes_a_present_section_to_its_writer(
    key: str,
    quarry_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    writers = section_writers(mocker)
    section = mocker.MagicMock()

    data = LayoutWriter(**writers).write(dataclasses.replace(quarry_layout, **{key: section}))

    writers[f"{key}_writer"].write.assert_called_once_with(section)
    assert writers[f"{key}_writer"].write.return_value == data[key]


@pytest.mark.parametrize("key", SECTIONS)
def test_write_leaves_out_an_empty_section(
    key: str,
    quarry_layout: QuarryLayout,
    mocker: pytest_mock.MockerFixture,
) -> None:
    writers = section_writers(mocker)

    data = LayoutWriter(**writers).write(quarry_layout)

    writers[f"{key}_writer"].write.assert_not_called()
    assert (key in data) is False


def test_write_then_read_with_every_section_round_trips(
    quarry_layout: QuarryLayout,
    terrace: Terrace,
    hillside: Hillside,
    edge_noise: EdgeNoise,
    roads: Roads,
    features: Features,
    climbs: Climbs,
    surfaces: Surfaces,
    forest: Forest,
    anchors: Anchors,
) -> None:
    layout = dataclasses.replace(
        quarry_layout,
        terrace=terrace,
        hillside=hillside,
        edge_noise=edge_noise,
        roads=roads,
        features=features,
        climbs=climbs,
        surfaces=surfaces,
        forest=forest,
        anchors=anchors,
    )

    assert layout == LayoutReader().read(LayoutWriter().write(layout))


def test_read_takes_the_oldest_format_version(layout_data: dict[str, Any], quarry_layout: QuarryLayout) -> None:
    layout_data["format_version"] = LAYOUT_MIN_FORMAT_VERSION

    assert quarry_layout == LayoutReader().read(layout_data)
