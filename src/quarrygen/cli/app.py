from pathlib import Path
from typing import Annotated, NoReturn

import typer

from quarrygen.constants import ERROR_EXIT_CODE, MIN_OUTLINE_SAMPLE_SPACING, OUTLINE_SAMPLE_SPACING
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.outline.outline_report import OutlineReportFormatter
from quarrygen.services.outline.outline_sampler import sample_outline

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def main() -> None:
    pass


def fail(error: Exception) -> NoReturn:
    typer.echo(f"error: {error}", err=True)
    raise typer.Exit(ERROR_EXIT_CODE)


@app.command(help="Print the size, length and area of a layout's outline.")
def outline(
    layout: Annotated[Path, typer.Argument(help="Quarry layout JSON file")],
    spacing: Annotated[
        float, typer.Option(min=MIN_OUTLINE_SAMPLE_SPACING, help="Outline sample spacing in metres")
    ] = OUTLINE_SAMPLE_SPACING,
) -> None:
    try:
        quarry = load_layout(layout)
    except (LayoutFormatError, OSError) as error:
        fail(error)
    typer.echo(OutlineReportFormatter().format(quarry, sample_outline(quarry.outline, spacing)))
