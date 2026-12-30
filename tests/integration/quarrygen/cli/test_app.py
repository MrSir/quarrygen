import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from quarrygen.cli.app import app
from quarrygen.constants import ERROR_EXIT_CODE, LAYOUT_FORMAT_VERSION, LAYOUT_FORMAT_VERSION_KEY
from quarrygen.services.build.build_file import load_build, to_json
from quarrygen.services.build.quarry_build import QuarryBuild
from tests.constants.build import BUILD_OUTPUT_FILE
from tests.constants.layout import CLI_REPORT_LINE_COUNT, MISSING_LAYOUT_FILE, SAVED_LAYOUT_FILE


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_outline_reports_the_circle_fixture(runner: CliRunner, circle_layout_path: Path) -> None:
    result = runner.invoke(app, ["outline", str(circle_layout_path)])

    lines = result.stdout.splitlines()
    assert 0 == result.exit_code
    assert CLI_REPORT_LINE_COUNT == len(lines)
    assert "map 500.0 x 500.0 m" == lines[0]
    assert lines[1].startswith("outline 16 control points, ")
    assert "bounding box 200.0 x 200.0 m, from (150.0, 150.0) to (350.0, 350.0)" == lines[3]
    assert "edge margins west 150.0, east 150.0, south 150.0, north 150.0 m" == lines[4]


def test_outline_with_a_coarser_spacing_has_fewer_segments(runner: CliRunner, circle_layout_path: Path) -> None:
    fine = runner.invoke(app, ["outline", str(circle_layout_path)])
    coarse = runner.invoke(app, ["outline", str(circle_layout_path), "--spacing", "10"])

    assert 0 == coarse.exit_code
    assert "outline 16 control points, 64 polyline segments" == coarse.stdout.splitlines()[1]
    assert fine.stdout.splitlines()[1] != coarse.stdout.splitlines()[1]


def test_outline_fails_for_a_missing_file(runner: CliRunner, tmp_path: Path) -> None:
    result = runner.invoke(app, ["outline", str(tmp_path / MISSING_LAYOUT_FILE)])

    assert ERROR_EXIT_CODE == result.exit_code
    assert result.stderr.startswith("error: ")
    assert "" == result.stdout


def test_outline_fails_for_invalid_json(runner: CliRunner, tmp_path: Path) -> None:
    path = tmp_path / SAVED_LAYOUT_FILE
    path.write_text("[", encoding="utf-8")

    result = runner.invoke(app, ["outline", str(path)])

    assert ERROR_EXIT_CODE == result.exit_code
    assert result.stderr.startswith(f"error: {path}: is not valid JSON")


def test_outline_fails_for_a_newer_format_version(
    runner: CliRunner,
    tmp_path: Path,
    circle_layout_path: Path,
) -> None:
    data = json.loads(circle_layout_path.read_text(encoding="utf-8"))
    data[LAYOUT_FORMAT_VERSION_KEY] = LAYOUT_FORMAT_VERSION + 1
    path = tmp_path / SAVED_LAYOUT_FILE
    path.write_text(json.dumps(data), encoding="utf-8")

    result = runner.invoke(app, ["outline", str(path)])

    assert ERROR_EXIT_CODE == result.exit_code
    assert result.stderr.startswith(
        f"error: layout.format_version: format version {LAYOUT_FORMAT_VERSION + 1} is newer"
    )


def test_build_writes_the_same_build_file_as_the_shared_build(
    runner: CliRunner, build_layout_path: Path, quarry_build: QuarryBuild, tmp_path: Path
) -> None:
    output = tmp_path / BUILD_OUTPUT_FILE

    result = runner.invoke(app, ["build", str(build_layout_path), str(output)])

    expected = tmp_path / f"expected_{BUILD_OUTPUT_FILE}"
    to_json(quarry_build, expected)
    build = load_build(output)
    assert expected.read_bytes() == output.read_bytes()
    assert (0, f"wrote {output}") == (result.exit_code, result.stdout.strip())
    assert ("main_climb_start", (501, 501)) == (build.anchors[0].name, build.heights.shape)


def test_build_fails_for_a_layout_without_climbs(runner: CliRunner, features_layout_path: Path, tmp_path: Path) -> None:
    output = tmp_path / BUILD_OUTPUT_FILE

    result = runner.invoke(app, ["build", str(features_layout_path), str(output)])

    assert (ERROR_EXIT_CODE, "error: layout.climbs: missing", False) == (
        result.exit_code,
        result.stderr.strip(),
        output.exists(),
    )


def test_build_fails_for_a_missing_layout(runner: CliRunner, tmp_path: Path) -> None:
    output = tmp_path / BUILD_OUTPUT_FILE

    result = runner.invoke(app, ["build", str(tmp_path / MISSING_LAYOUT_FILE), str(output)])

    assert (ERROR_EXIT_CODE, True, False) == (result.exit_code, result.stderr.startswith("error: "), output.exists())
