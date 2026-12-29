from pathlib import Path

import pytest
import pytest_mock
import typer
from typer.testing import CliRunner

from quarrygen.cli.app import app, fail
from quarrygen.constants import ERROR_EXIT_CODE, OUTLINE_SAMPLE_SPACING
from quarrygen.services.layout.layout_fields import LayoutFormatError
from tests.constants.build import BUILD_OUTPUT_FILE
from tests.constants.layout import (
    CLI_LOAD_PROBLEM,
    CLI_REPORT,
    CLI_SPACING,
    CLI_TOO_SMALL_SPACING,
    CLI_USAGE_EXIT_CODE,
    MISSING_LAYOUT_FILE,
)

APP = "quarrygen.cli.app"


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_fail(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(typer.Exit) as exit_info:
        fail(ValueError("broken"))

    assert ERROR_EXIT_CODE == exit_info.value.exit_code
    assert "error: broken\n" == capsys.readouterr().err


def test_main_without_arguments_shows_help(runner: CliRunner) -> None:
    result = runner.invoke(app, [])

    assert CLI_USAGE_EXIT_CODE == result.exit_code
    assert "outline" in result.output


@pytest.mark.parametrize(
    ("extra_arguments", "spacing"),
    [([], OUTLINE_SAMPLE_SPACING), (["--spacing", str(CLI_SPACING)], CLI_SPACING)],
)
def test_outline(
    extra_arguments: list[str],
    spacing: float,
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout")
    sample_outline = mocker.patch(f"{APP}.sample_outline")
    formatter_class = mocker.patch(f"{APP}.OutlineReportFormatter")
    formatter_class.return_value.format.return_value = CLI_REPORT

    result = runner.invoke(app, ["outline", str(tmp_path), *extra_arguments])

    assert 0 == result.exit_code
    assert f"{CLI_REPORT}\n" == result.stdout
    load_layout.assert_called_once_with(tmp_path)
    sample_outline.assert_called_once_with(load_layout.return_value.outline, spacing)
    formatter_class.return_value.format.assert_called_once_with(load_layout.return_value, sample_outline.return_value)


@pytest.mark.parametrize(
    "error",
    [LayoutFormatError("layout", CLI_LOAD_PROBLEM), FileNotFoundError(CLI_LOAD_PROBLEM)],
)
def test_outline_reports_load_errors(
    error: Exception,
    runner: CliRunner,
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout", side_effect=error)
    sample_outline = mocker.patch(f"{APP}.sample_outline")

    result = runner.invoke(app, ["outline", str(tmp_path / MISSING_LAYOUT_FILE)])

    assert ERROR_EXIT_CODE == result.exit_code
    assert f"error: {error}\n" == result.stderr
    load_layout.assert_called_once_with(tmp_path / MISSING_LAYOUT_FILE)
    sample_outline.assert_not_called()


def test_outline_rejects_too_small_spacing(
    runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout")

    result = runner.invoke(app, ["outline", str(tmp_path), "--spacing", CLI_TOO_SMALL_SPACING])

    assert CLI_USAGE_EXIT_CODE == result.exit_code
    load_layout.assert_not_called()


def test_outline_requires_a_layout(runner: CliRunner, mocker: pytest_mock.MockerFixture) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout")

    result = runner.invoke(app, ["outline"])

    assert CLI_USAGE_EXIT_CODE == result.exit_code
    load_layout.assert_not_called()


def test_main_help_lists_the_build_command(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--help"])

    assert (0, True) == (result.exit_code, "build" in result.output)


def test_build_builds_the_layout_and_writes_the_build_file(
    runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout")
    build_quarry = mocker.patch(f"{APP}.build_quarry")
    to_json = mocker.patch(f"{APP}.to_json")
    output = tmp_path / BUILD_OUTPUT_FILE

    result = runner.invoke(app, ["build", str(tmp_path), str(output)])

    assert 0 == result.exit_code
    assert f"wrote {output}\n" == result.stdout
    load_layout.assert_called_once_with(tmp_path)
    build_quarry.assert_called_once_with(load_layout.return_value)
    to_json.assert_called_once_with(build_quarry.return_value, output)


@pytest.mark.parametrize(
    "error",
    [LayoutFormatError("layout", CLI_LOAD_PROBLEM), FileNotFoundError(CLI_LOAD_PROBLEM)],
)
def test_build_reports_load_errors(
    error: Exception, runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout", side_effect=error)
    build_quarry = mocker.patch(f"{APP}.build_quarry")
    to_json = mocker.patch(f"{APP}.to_json")

    result = runner.invoke(app, ["build", str(tmp_path / MISSING_LAYOUT_FILE), str(tmp_path / BUILD_OUTPUT_FILE)])

    assert ERROR_EXIT_CODE == result.exit_code
    assert f"error: {error}\n" == result.stderr
    load_layout.assert_called_once_with(tmp_path / MISSING_LAYOUT_FILE)
    build_quarry.assert_not_called()
    to_json.assert_not_called()


@pytest.mark.parametrize(
    "error",
    [LayoutFormatError("layout.climbs", "missing"), ValueError("anchor mud_start: ground slope 0.200 is steeper")],
)
def test_build_reports_build_errors_without_writing(
    error: Exception, runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    mocker.patch(f"{APP}.load_layout")
    build_quarry = mocker.patch(f"{APP}.build_quarry", side_effect=error)
    to_json = mocker.patch(f"{APP}.to_json")

    result = runner.invoke(app, ["build", str(tmp_path), str(tmp_path / BUILD_OUTPUT_FILE)])

    assert ERROR_EXIT_CODE == result.exit_code
    assert f"error: {error}\n" == result.stderr
    build_quarry.assert_called_once()
    to_json.assert_not_called()


@pytest.mark.parametrize("arguments", [["build"], ["build", "layout.json"]])
def test_build_requires_a_layout_and_an_output(
    arguments: list[str], runner: CliRunner, mocker: pytest_mock.MockerFixture
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout")

    result = runner.invoke(app, arguments)

    assert CLI_USAGE_EXIT_CODE == result.exit_code
    load_layout.assert_not_called()


def test_walls_writes_every_section_into_a_new_folder(
    runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout")
    wall_sections = mocker.patch(f"{APP}.wall_sections", return_value=iter(("first", "second")))
    writer = mocker.patch(f"{APP}.WallFileWriter")
    writer.return_value.write.side_effect = lambda section, folder: folder / f"{section}.json"
    output = tmp_path / "new" / "walls"

    result = runner.invoke(app, ["walls", str(tmp_path), str(output)])

    assert 0 == result.exit_code
    assert f"wrote {output / 'first.json'}\nwrote {output / 'second.json'}\n" == result.stdout
    assert output.is_dir() is True
    load_layout.assert_called_once_with(tmp_path)
    wall_sections.assert_called_once_with(load_layout.return_value)


@pytest.mark.parametrize("error", [LayoutFormatError("layout.walls", "missing"), FileNotFoundError(CLI_LOAD_PROBLEM)])
def test_walls_reports_errors(
    error: Exception, runner: CliRunner, tmp_path: Path, mocker: pytest_mock.MockerFixture
) -> None:
    load_layout = mocker.patch(f"{APP}.load_layout")
    wall_sections = mocker.patch(f"{APP}.wall_sections", side_effect=error)

    result = runner.invoke(app, ["walls", str(tmp_path), str(tmp_path)])

    assert (ERROR_EXIT_CODE, f"error: {error}\n") == (result.exit_code, result.stderr)
    wall_sections.assert_called_once_with(load_layout.return_value)
