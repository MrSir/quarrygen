from pathlib import Path
from typing import Annotated, NoReturn

import typer

from quarrygen.constants import (
    ERROR_EXIT_CODE,
    MIN_OUTLINE_SAMPLE_SPACING,
    OUTLINE_SAMPLE_SPACING,
    RELIEF_MAP_SPACING,
)
from quarrygen.services.build.build_file import to_json
from quarrygen.services.build.quarry_build import build as build_quarry
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.outline.outline_report import OutlineReportFormatter
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.walls.quarry_walls import quarry_walls
from quarrygen.services.walls.relief_map import save_relief_map
from quarrygen.services.walls.relief_projector import project_mesh_file
from quarrygen.services.walls.wall_file import WallFileWriter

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


@app.command(help="Build the quarry's heights, surfaces, forest mask and anchors into a JSON file.")
def build(
    layout: Annotated[Path, typer.Argument(help="Quarry layout JSON file")],
    output: Annotated[Path, typer.Argument(help="Build JSON file to write")],
) -> None:
    try:
        quarry = build_quarry(load_layout(layout))
    except (ValueError, OSError) as error:
        fail(error)
    to_json(quarry, output)
    typer.echo(f"wrote {output}")


@app.command(help="Build the wall sections a layout lists, one JSON mesh file each.")
def walls(
    layout: Annotated[Path, typer.Argument(help="Quarry layout JSON file")],
    relief_maps: Annotated[Path, typer.Argument(help="Folder holding the relief maps the layout names")],
    output: Annotated[Path, typer.Argument(help="Folder to write the sections to")],
) -> None:
    try:
        output.mkdir(parents=True, exist_ok=True)
        for section in quarry_walls(load_layout(layout), relief_maps).sections():
            typer.echo(f"wrote {WallFileWriter().write(section, output)}")
    except (ValueError, OSError) as error:
        fail(error)


@app.command(help="Project a cliff mesh flat into a relief map.")
def relief(
    mesh: Annotated[Path, typer.Argument(help="Mesh JSON file with vertices in metres and triangles")],
    output: Annotated[Path, typer.Argument(help="Relief map JSON file to write")],
    spacing: Annotated[float, typer.Option(help="Relief map cell size in metres")] = RELIEF_MAP_SPACING,
) -> None:
    try:
        save_relief_map(project_mesh_file(mesh, spacing), output)
    except (ValueError, OSError) as error:
        fail(error)
    typer.echo(f"wrote {output}")
