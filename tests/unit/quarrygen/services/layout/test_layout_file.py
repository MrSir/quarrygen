import json
from pathlib import Path
from typing import Any

import pytest
import pytest_mock

from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.layout_file import LayoutReader, LayoutWriter, load_layout, save_layout
from quarrygen.services.layout.quarry_layout import QuarryLayout
from tests.constants import SAVED_LAYOUT_FILE

LAYOUT_FILE = "quarrygen.services.layout.layout_file"


def test_read(layout_data: dict[str, Any], quarry_layout: QuarryLayout) -> None:
    assert quarry_layout == LayoutReader().read(layout_data)


@pytest.mark.parametrize(
    ("version", "message"),
    [
        (2, "layout.format_version: format version 2 is newer than this quarrygen supports (1); update quarrygen"),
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
