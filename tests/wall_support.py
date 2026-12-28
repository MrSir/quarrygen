from typing import Any

import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON, LOWER_FACE_INDEX
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.layout.layout_fields import LayoutFields
from quarrygen.services.layout.quarry_layout import QuarryWalls
from quarrygen.services.layout.walls_section import WallsReader
from quarrygen.services.walls.styled_relief import styled_relief
from quarrygen.services.walls.wall_mesh import WallMesh
from quarrygen.services.walls.wall_runs import WallRun, WallSpan
from quarrygen.services.walls.wall_section import WallSection, WallSectionBuilder
from quarrygen.services.walls.wall_styles import WallStyles
from quarrygen.services.walls.wall_surface import WallSurfaceBuilder
from tests.constants.faces import FACE_CIRCLE_CENTRE
from tests.constants.walls import (
    WALL_CIRCLE_LEAN,
    WALL_CIRCLE_RADIUS,
    WALL_CIRCLE_RISE,
    WALL_DATA,
    WALLS_PATH,
)
from tests.face_circle import circle_face_line


def quarry_walls(**changes: Any) -> QuarryWalls:
    return WallsReader().read(LayoutFields({**WALL_DATA, **changes}, WALLS_PATH))


def wall_line(rise: float = WALL_CIRCLE_RISE, lean: float = WALL_CIRCLE_LEAN) -> FaceLine:
    return circle_face_line(WALL_CIRCLE_RADIUS, WALL_CIRCLE_RADIUS + lean * rise, rise)


def wall_styles(walls: QuarryWalls, line: FaceLine) -> WallStyles:
    return WallStyles(walls.zones, LOWER_FACE_INDEX, walls.style_blend, line, np.asarray(FACE_CIRCLE_CENTRE))


def surface_builder(walls: QuarryWalls, line: FaceLine) -> WallSurfaceBuilder:
    styles = wall_styles(walls, line)
    return WallSurfaceBuilder(walls, line, styled_relief(walls, line, LOWER_FACE_INDEX, styles), styles)


def wall_section(walls: QuarryWalls, line: FaceLine, span: WallSpan) -> WallSection:
    return WallSectionBuilder(walls, surface_builder(walls, line)).build(span, line.highest_rise())


def wall_span(start: float, end: float, run: WallRun | None = None) -> WallSpan:
    return WallSpan("Lower01", LOWER_FACE_INDEX, run or WallRun(start, end), start, end)


def welded(mesh: WallMesh) -> tuple[FloatArray, Int64Array]:
    places, indices = np.unique(mesh.vertices, axis=0, return_inverse=True)
    return places, np.asarray(indices.ravel()[mesh.triangles], dtype=np.int64)


def triangle_areas(mesh: WallMesh) -> FloatArray:
    corners = mesh.vertices[mesh.triangles]
    crossed = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    return np.asarray(np.linalg.norm(crossed, axis=1) / 2.0, dtype=np.float64)


def open_edges(triangles: Int64Array) -> int:
    counts: dict[tuple[int, int], int] = {}
    for corners in triangles.tolist():
        for first, second in zip(corners, (*corners[1:], corners[0]), strict=True):
            counts[first, second] = counts.get((first, second), 0) + 1
    return sum(1 for (first, second), count in counts.items() if count != 1 or counts.get((second, first), 0) != 1)


def volume(mesh: WallMesh) -> float:
    corners = mesh.vertices[mesh.triangles] - np.mean(mesh.vertices, axis=0)
    return float(np.sum(corners[:, 0] * np.cross(corners[:, 1], corners[:, 2])) / 6.0)


def height_over_the_top(mesh: WallMesh, overlap: float) -> float:
    is_top = np.all(mesh.normals == (0.0, 0.0, 1.0), axis=1)
    top = mesh.vertices[mesh.triangles[np.all(is_top[mesh.triangles], axis=1)]]
    rock = mesh.vertices[(mesh.vertices[:, 2] > np.min(top[..., 2])) & ~is_top]
    first, across, up = top[:, 0], top[:, 1] - top[:, 0], top[:, 2] - top[:, 0]
    areas = across[:, 0] * up[:, 1] - across[:, 1] * up[:, 0]
    seen = np.abs(areas) > GEOMETRY_EPSILON
    first, across, up, areas = first[seen], across[seen], up[seen], areas[seen]
    offsets = rock[:, np.newaxis, :2] - first[:, :2]
    shares_across = (offsets[..., 0] * up[:, 1] - offsets[..., 1] * up[:, 0]) / areas
    shares_up = (across[:, 0] * offsets[..., 1] - across[:, 1] * offsets[..., 0]) / areas
    depths = (
        shares_across * np.abs(areas) / np.linalg.norm(up[:, :2], axis=1),
        shares_up * np.abs(areas) / np.linalg.norm(across[:, :2], axis=1),
        (1.0 - shares_across - shares_up) * np.abs(areas) / np.linalg.norm((up - across)[:, :2], axis=1),
    )
    under = np.min(depths, axis=0) >= overlap
    assert bool(np.any(seen)) is True
    heights = first[:, 2] + shares_across * across[:, 2] + shares_up * up[:, 2]
    return float(np.max((rock[:, 2, np.newaxis] - heights)[under], initial=-np.inf))


def edge_vertices(mesh: WallMesh, station: float) -> FloatArray:
    places = mesh.vertices[mesh.uvs[:, 0] == station]
    return np.unique(places, axis=0)
