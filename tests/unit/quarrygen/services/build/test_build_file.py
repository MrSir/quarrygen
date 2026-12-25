import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import BUILD_FORMAT_VERSION
from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.build.build_file import BuildReader, BuildWriter, load_build, to_json
from quarrygen.services.build.quarry_build import FenceLine, QuarryBuild
from quarrygen.services.faces.face_placement import FacePlacement, FaceWall
from quarrygen.services.layout.quarry_layout import PlayableBounds
from quarrygen.services.rocks.rock_piles import RockPlacement
from quarrygen.services.surfaces.surface_map import SurfaceGrid
from tests.constants.build import BUILD_OUTPUT_FILE, BUILD_PLAYABLE_BOUNDS
from tests.constants.terrain import COARSE_HEIGHT_SPACING

BUILD_FILE = "quarrygen.services.build.build_file"


def quarry_build() -> QuarryBuild:
    return QuarryBuild(
        COARSE_HEIGHT_SPACING,
        np.array([[1.0, 2.5], [3.0, 4.25]]),
        SurfaceGrid(("Grass", "Rock"), np.array([[0, 1], [1, 0]], dtype=np.uint8)),
        np.array([[1, 0], [0, 0]], dtype=np.uint8),
        PlayableBounds(*BUILD_PLAYABLE_BOUNDS),
        (Anchor("start", 1.0, 2.0, 3.0, 45.0),),
        (Anchor("benchmark_route_000", 4.0, 5.0, 6.0, -90.0), Anchor("benchmark_route_001", 7.0, 8.0, 9.0, 0.0)),
        np.array([[0.0, 1.0, 2.0], [3.0, 4.0, 5.0]]),
        (FenceLine("west_viewpoint", np.array([[1.0, 1.0, 1.0], [2.0, 2.0, 2.0]])),),
        (FacePlacement("FaceA", 1.0, 2.0, 3.0, 45.0, 30.0, (1.0, 0.9, 1.1)),),
        (FaceWall(4.0, 5.0, 6.0, 45.0, (0.5, 10.0, 2.5)),),
        (RockPlacement("BoulderA", 1.0, 2.0, 3.0, 45.0, 5.0, -5.0, 1.1),),
    )


def build_data() -> dict[str, Any]:
    return {
        "format_version": BUILD_FORMAT_VERSION,
        "spacing": COARSE_HEIGHT_SPACING,
        "heights": [[1.0, 2.5], [3.0, 4.25]],
        "surfaces": {"names": ["Grass", "Rock"], "indices": [[0, 1], [1, 0]]},
        "forest_mask": [[1, 0], [0, 0]],
        "playable_bounds": list(BUILD_PLAYABLE_BOUNDS),
        "anchors": [{"name": "start", "position": [1.0, 2.0, 3.0], "yaw_degrees": 45.0}],
        "benchmark_route": [
            {"name": "benchmark_route_000", "position": [4.0, 5.0, 6.0], "yaw_degrees": -90.0},
            {"name": "benchmark_route_001", "position": [7.0, 8.0, 9.0], "yaw_degrees": 0.0},
        ],
        "trail": [[0.0, 1.0, 2.0], [3.0, 4.0, 5.0]],
        "fences": [{"name": "west_viewpoint", "points": [[1.0, 1.0, 1.0], [2.0, 2.0, 2.0]]}],
        "cut_faces": [
            {
                "piece": "FaceA",
                "position": [1.0, 2.0, 3.0],
                "yaw_degrees": 45.0,
                "pitch_degrees": 30.0,
                "scale": [1.0, 0.9, 1.1],
            }
        ],
        "toe_walls": [{"position": [4.0, 5.0, 6.0], "yaw_degrees": 45.0, "size": [0.5, 10.0, 2.5]}],
        "rocks": [
            {
                "piece": "BoulderA",
                "position": [1.0, 2.0, 3.0],
                "yaw_degrees": 45.0,
                "pitch_degrees": 5.0,
                "roll_degrees": -5.0,
                "scale": 1.1,
            }
        ],
    }


def assert_same_build(expected: QuarryBuild, actual: QuarryBuild) -> None:
    assert (expected.spacing, expected.surfaces.names, expected.anchors, expected.benchmark_route) == (
        actual.spacing,
        actual.surfaces.names,
        actual.anchors,
        actual.benchmark_route,
    )
    np.testing.assert_array_equal(expected.heights, actual.heights)
    np.testing.assert_array_equal(expected.surfaces.indices, actual.surfaces.indices)
    np.testing.assert_array_equal(expected.forest_mask, actual.forest_mask)
    assert expected.playable_bounds == actual.playable_bounds
    assert expected.cut_faces == actual.cut_faces
    assert expected.toe_walls == actual.toe_walls
    assert expected.rocks == actual.rocks
    np.testing.assert_array_equal(expected.trail, actual.trail)
    assert [fence.name for fence in expected.fences] == [fence.name for fence in actual.fences]
    for expected_fence, actual_fence in zip(expected.fences, actual.fences, strict=True):
        np.testing.assert_array_equal(expected_fence.points, actual_fence.points)


def test_writer_write_gives_plain_json_values() -> None:
    assert build_data() == BuildWriter().write(quarry_build())


def test_writer_write_is_json_serialisable() -> None:
    assert build_data() == json.loads(json.dumps(BuildWriter().write(quarry_build())))


def test_writer_anchor_is_its_name_position_and_yaw() -> None:
    assert {"name": "gate", "position": [1.0, 2.0, 3.0], "yaw_degrees": 10.0} == BuildWriter.anchor(
        Anchor("gate", 1.0, 2.0, 3.0, 10.0)
    )


def test_writer_write_file_writes_the_json_with_a_trailing_newline(tmp_path: Path) -> None:
    path = tmp_path / BUILD_OUTPUT_FILE

    BuildWriter().write_file(quarry_build(), path)

    text = path.read_bytes().decode("utf-8")
    assert (build_data(), True, False) == (json.loads(text), text.endswith("}\n"), "\r\n" in text)


def test_reader_read_gives_back_the_build() -> None:
    assert_same_build(quarry_build(), BuildReader().read(build_data()))


def test_writer_write_carries_the_format_version_with_the_playable_bounds() -> None:
    data = BuildWriter().write(quarry_build())

    assert (BUILD_FORMAT_VERSION, list(BUILD_PLAYABLE_BOUNDS)) == (data["format_version"], data["playable_bounds"])


def test_reader_read_gives_no_cut_faces_for_a_build_without_them() -> None:
    data = build_data()
    del data["cut_faces"]

    assert () == BuildReader().read(data).cut_faces


def test_reader_read_gives_no_toe_walls_for_a_build_without_them() -> None:
    data = build_data()
    del data["toe_walls"]

    assert () == BuildReader().read(data).toe_walls


def test_reader_read_gives_no_rocks_for_a_build_without_them() -> None:
    data = build_data()
    del data["rocks"]

    assert () == BuildReader().read(data).rocks


def test_reader_rock_reads_whole_numbers_as_floats() -> None:
    result = BuildReader.rock({
        "piece": "BoulderA",
        "position": [1, 2, 3],
        "yaw_degrees": 90,
        "pitch_degrees": 1,
        "roll_degrees": 2,
        "scale": 1,
    })

    assert RockPlacement("BoulderA", 1.0, 2.0, 3.0, 90.0, 1.0, 2.0, 1.0) == result
    assert [float] * 7 == [
        type(value)
        for value in (
            result.x,
            result.y,
            result.z,
            result.yaw_degrees,
            result.pitch_degrees,
            result.roll_degrees,
            result.scale,
        )
    ]


def test_reader_toe_wall_reads_whole_numbers_as_floats() -> None:
    result = BuildReader.toe_wall({"position": [1, 2, 3], "yaw_degrees": 90, "size": [1, 4, 2]})

    assert FaceWall(1.0, 2.0, 3.0, 90.0, (1.0, 4.0, 2.0)) == result
    assert [float] * 7 == [type(value) for value in (result.x, result.y, result.z, result.yaw_degrees, *result.size)]


def test_reader_read_gives_whole_number_bounds_as_floats() -> None:
    data = build_data()
    data["playable_bounds"] = [1, 2, 3, 4]

    result = BuildReader().read(data).playable_bounds

    assert (PlayableBounds(1.0, 2.0, 3.0, 4.0), float) == (result, type(result.x_min))


def test_reader_read_gives_numpy_arrays_of_the_build_types() -> None:
    result = BuildReader().read(build_data())

    assert [np.dtype(np.float64), np.dtype(np.uint8), np.dtype(np.uint8), np.dtype(np.float64)] == [
        result.heights.dtype,
        result.surfaces.indices.dtype,
        result.forest_mask.dtype,
        result.trail.dtype,
    ]


@pytest.mark.parametrize("version", [BUILD_FORMAT_VERSION, BUILD_FORMAT_VERSION - 1])
def test_reader_check_version_accepts_this_or_an_older_version(version: int) -> None:
    BuildReader.check_version({"format_version": version})


def test_reader_check_version_rejects_a_newer_version() -> None:
    with pytest.raises(ValueError, match=rf"^format_version: {BUILD_FORMAT_VERSION + 1} is newer than"):
        BuildReader.check_version({"format_version": BUILD_FORMAT_VERSION + 1})


def test_reader_read_rejects_a_newer_version() -> None:
    data = build_data()
    data["format_version"] = BUILD_FORMAT_VERSION + 1

    with pytest.raises(ValueError, match=r"is newer than this quarrygen supports"):
        BuildReader().read(data)


def test_reader_anchor_reads_whole_numbers_as_floats() -> None:
    result = BuildReader.anchor({"name": "gate", "position": [1, 2, 3], "yaw_degrees": 90})

    assert (Anchor("gate", 1.0, 2.0, 3.0, 90.0), float) == (result, type(result.x))


def test_reader_read_file_reads_what_the_writer_wrote(tmp_path: Path) -> None:
    path = tmp_path / BUILD_OUTPUT_FILE
    BuildWriter().write_file(quarry_build(), path)

    assert_same_build(quarry_build(), BuildReader().read_file(path))


def test_reader_read_file_raises_for_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        BuildReader().read_file(tmp_path / BUILD_OUTPUT_FILE)


def test_to_json_writes_with_the_build_writer(tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    writer = mocker.patch(f"{BUILD_FILE}.BuildWriter")
    build = quarry_build()

    to_json(build, tmp_path)

    writer.return_value.write_file.assert_called_once_with(build, tmp_path)


def test_load_build_reads_with_the_build_reader(tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    reader = mocker.patch(f"{BUILD_FILE}.BuildReader")

    result = load_build(tmp_path)

    reader.return_value.read_file.assert_called_once_with(tmp_path)
    assert reader.return_value.read_file.return_value == result
