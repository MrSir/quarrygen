from pathlib import Path

import pytest
import pytest_mock
import typer
from typer.testing import CliRunner

from quarrygen.cli.app import app, fail
from quarrygen.constants import ERROR_EXIT_CODE, OUTLINE_SAMPLE_SPACING
from quarrygen.services.layout.layout_fields import LayoutFormatError
from tests.constants import (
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
