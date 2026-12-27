from collections.abc import Iterator
from pathlib import Path

import numpy as np

from quarrygen.constants import (
    GENERATED_RELIEF,
    LAYOUT_INDEX_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_SECTIONS_KEY,
    LAYOUT_TERRACE_KEY,
    LAYOUT_WALLS_KEY,
)
from quarrygen.services.faces.face_lines import FaceLine, FaceLineSurveyor
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, QuarryWalls, WallSectionSpot
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import pit_height_field
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.walls.blasted_relief import blasted_relief, wall_swell
from quarrygen.services.walls.relief_map import ReliefMap, load_relief_map
from quarrygen.services.walls.scanned_relief import ScannedRelief, ScanPatches
from quarrygen.services.walls.wall_noise import whole_cells
from quarrygen.services.walls.wall_relief import WallRelief
from quarrygen.services.walls.wall_section import WallSection, WallSectionBuilder
from quarrygen.services.walls.wall_surface import WallSurfaceBuilder


class QuarryWallBuilder:
    def __init__(self, walls: QuarryWalls, surveyor: FaceLineSurveyor, maps: tuple[ReliefMap, ...]) -> None:
        self._walls = walls
        self._surveyor = surveyor
        self._maps = maps

    def sections(self) -> Iterator[WallSection]:
        for spot in self._walls.sections:
            yield self.section(spot)

    def section(self, spot: WallSectionSpot) -> WallSection:
        line = self._surveyor.survey(spot.face)
        edges = np.linspace(0.0, line.length(), whole_cells(line.length(), self._walls.section_length) + 1)
        if not 0 <= spot.index < len(edges) - 1:
            raise LayoutFormatError(
                f"{LAYOUT_ROOT_NAME}.{LAYOUT_WALLS_KEY}.{LAYOUT_SECTIONS_KEY}.{LAYOUT_INDEX_KEY}",
                f"{spot.name} must be between 0 and {len(edges) - 2}, is {spot.index}",
            )
        surfaces = WallSurfaceBuilder(self._walls, line, self.relief(spot, line))
        return WallSectionBuilder(self._walls, surfaces).build(
            spot.name, float(edges[spot.index]), float(edges[spot.index + 1])
        )

    def relief(self, spot: WallSectionSpot, line: FaceLine) -> WallRelief:
        seed, loop = self._walls.seed + spot.face, line.length()
        if spot.relief == GENERATED_RELIEF:
            return blasted_relief(seed, self._walls.blasted, loop)
        return ScannedRelief(
            wall_swell(seed, self._walls.blasted, loop),
            ScanPatches(seed, self._maps, self._walls.scanned.patch_size, loop),
        )


def quarry_walls(layout: QuarryLayout, maps_folder: Path) -> QuarryWallBuilder:
    if layout.walls is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_WALLS_KEY}", "missing")
    if layout.terrace is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_TERRACE_KEY}", "missing")
    lines = NormalLines(sample_outline(layout.outline))
    return QuarryWallBuilder(
        layout.walls,
        FaceLineSurveyor(pit_height_field(layout), lines, NormalLineSearch(lines), layout.terrace.face_rounding),
        tuple(load_relief_map(maps_folder / f"{name}.json") for name in layout.walls.scanned.maps),
    )
