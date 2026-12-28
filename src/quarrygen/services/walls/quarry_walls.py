from collections.abc import Iterator

from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import QuarryWalls
from quarrygen.services.walls.styled_relief import styled_relief
from quarrygen.services.walls.wall_runs import WallPlanner, WallRun, WallSpan
from quarrygen.services.walls.wall_section import WallSection, WallSectionBuilder
from quarrygen.services.walls.wall_styles import WallStyles
from quarrygen.services.walls.wall_surface import WallFoot, WallSurfaceBuilder


class QuarryWallBuilder:
    def __init__(
        self, walls: QuarryWalls, lines: tuple[FaceLine, ...], pit_centre: FloatArray, planner: WallPlanner
    ) -> None:
        self._walls = walls
        self._lines = lines
        self._pit_centre = pit_centre
        self._planner = planner

    def spans(self) -> tuple[WallSpan, ...]:
        return tuple(span for face, line in enumerate(self._lines) for span in self._planner.spans(line, face))

    def runs(self) -> tuple[tuple[int, WallRun], ...]:
        return tuple(dict.fromkeys((span.face, span.run) for span in self.spans()))

    def foot(self, face: int, run: WallRun, stations: FloatArray) -> WallFoot:
        return self._surfaces(self._lines[face], face).foot(run, stations)

    def sections(self) -> Iterator[WallSection]:
        builders = tuple(self._builder(line, face) for face, line in enumerate(self._lines))
        for span in self.spans():
            yield builders[span.face].build(span, self._lines[span.face].highest_rise())

    def _builder(self, line: FaceLine, face: int) -> WallSectionBuilder:
        return WallSectionBuilder(self._walls, self._surfaces(line, face))

    def _surfaces(self, line: FaceLine, face: int) -> WallSurfaceBuilder:
        styles = WallStyles(self._walls.zones, face, self._walls.style_blend, line, self._pit_centre)
        relief = styled_relief(self._walls, line, face, styles)
        return WallSurfaceBuilder(self._walls, line, relief, styles)
