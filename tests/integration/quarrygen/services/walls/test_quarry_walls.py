import itertools

import numpy as np
import pytest

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.build.quarry_build import QuarryBuilder, TerrainResult
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.roads.road_carver import RoadCarver
from quarrygen.services.roads.road_network import bench_areas, road_areas
from quarrygen.services.walls.quarry_walls import QuarryWallBuilder
from quarrygen.services.walls.wall_section import WallSection
from tests.constants.walls import BENCHED_RAMP_CLEARANCE, BENCHED_RAMP_REACH, WALL_DEGENERATE_AREA
from tests.wall_support import edge_vertices, open_edges, triangle_areas, volume, welded


def test_sections_are_closed_solids_in_every_lod(benched_sections: tuple[WallSection, ...]) -> None:
    lods = [lod for section in benched_sections for lod in section.lods]

    assert [0] * len(lods) == [open_edges(welded(lod)[1]) for lod in lods]
    assert bool(min(np.min(triangle_areas(lod)) for lod in lods) > WALL_DEGENERATE_AREA) is True
    assert bool(min(volume(lod) for lod in lods) > 0.0) is True


def test_neighbouring_sections_of_a_run_share_their_edge_in_every_lod(
    wall_builder: QuarryWallBuilder, benched_sections: tuple[WallSection, ...]
) -> None:
    pairs = [
        sections
        for (span, after), sections in zip(
            itertools.pairwise(wall_builder.spans()), itertools.pairwise(benched_sections), strict=True
        )
        if span.run == after.run and span.face == after.face
    ]

    assert bool(pairs) is True
    for first, second in pairs:
        for near, far in zip(first.lods, second.lods, strict=True):
            edge = edge_vertices(near, float(np.max(near.uvs[:, 0])))
            assert bool(len(edge)) is True
            np.testing.assert_array_equal(edge, edge_vertices(far, 0.0))


def test_sections_are_named_like_the_build(
    benched_builder: QuarryBuilder, benched_terrain: TerrainResult, benched_sections: tuple[WallSection, ...]
) -> None:
    names = tuple(section.name for section in benched_sections)

    assert benched_builder.wall_names(benched_terrain) == names
    assert len(names) == len(set(names))


def test_sections_are_the_same_every_time(
    wall_builder: QuarryWallBuilder, benched_sections: tuple[WallSection, ...]
) -> None:
    again = next(iter(wall_builder.sections()))

    for expected, actual in zip(benched_sections[0].lods, again.lods, strict=True):
        np.testing.assert_array_equal(expected.vertices, actual.vertices)
        np.testing.assert_array_equal(expected.triangles, actual.triangles)


@pytest.mark.parametrize("ramp", ["entrance_ramp", "floor_ramp"])
def test_rock_stands_clear_of_both_ramps(
    ramp: str, benched_terrain: TerrainResult, benched_sections: tuple[WallSection, ...]
) -> None:
    road = next(road for road in benched_terrain.network.ramps() if road.name == ramp)
    vertices = np.concatenate([lod.vertices for section in benched_sections for lod in section.lods])
    projection = PolylineDistance(road.centreline).project(vertices[:, :2], BENCHED_RAMP_REACH)
    above = vertices[:, 2] > np.interp(projection.stations, road.stations(), road.heights())

    clearance = np.min(projection.distances[above]) - road.width / 2.0

    assert bool(BENCHED_RAMP_CLEARANCE <= clearance < BENCHED_RAMP_REACH) is True


@pytest.mark.parametrize("face", [UPPER_FACE_INDEX, LOWER_FACE_INDEX])
def test_both_faces_have_a_wall_above_and_a_wall_under_their_ramp(
    face: int, benched_terrain: TerrainResult, wall_builder: QuarryWallBuilder, benched_builder: QuarryBuilder
) -> None:
    bench = benched_terrain.network.benches[face]
    line = benched_builder.face_lines(benched_terrain.network)[face]
    middle = bench.road.centreline[len(bench.road.centreline) // 2]
    near = np.flatnonzero(np.linalg.norm(line.toe - middle, axis=1) < bench.road.width)
    stations = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line.toe, axis=0), axis=1))])
    spans = [span for span in wall_builder.spans() if span.face == face]

    passes = np.split(near, np.flatnonzero(np.diff(near) > 1) + 1)
    covered = [any(span.start <= stations[at] <= span.end for span in spans for at in found) for found in passes]

    assert [True, True] == covered


def test_ramps_and_links_keep_their_crowned_surface_over_the_benches(
    benched_layout: QuarryLayout, benched_terrain: TerrainResult
) -> None:
    assert benched_layout.roads is not None
    network = benched_terrain.network
    shape = benched_terrain.featured.heights.shape
    ramp = network.floor_ramp.ramp
    mask = road_areas(network, shape)[-1].mask
    carver = RoadCarver(benched_layout.roads.crossfall, benched_layout.roads.shoulder)

    surface = carver.resurface(benched_terrain.featured.heights, ramp)

    np.testing.assert_allclose(surface[mask], benched_terrain.featured.heights[mask], atol=1e-6)
    assert bool(np.all(bench_areas(network, shape)[LOWER_FACE_INDEX].mask[mask])) is True
