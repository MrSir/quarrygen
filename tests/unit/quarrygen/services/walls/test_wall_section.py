import math

import numpy as np
import pytest

from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryWalls
from quarrygen.services.walls.wall_mesh import WallMesh
from quarrygen.services.walls.wall_runs import WallRun
from quarrygen.services.walls.wall_section import WallSection
from tests.constants.walls import (
    WALL_BACK_SPACINGS,
    WALL_CREST_LENGTH,
    WALL_CREST_LIMIT,
    WALL_CREST_OVERLAP,
    WALL_CREST_RUN,
    WALL_CREST_SEEDS,
    WALL_CREST_STEPS,
    WALL_DEGENERATE_AREA,
    WALL_EDGE_VALUES,
    WALL_FACE_ANGLES,
    WALL_FACE_HEIGHTS,
    WALL_GAME_LEAN,
    WALL_GAME_SPACING,
    WALL_GAME_TRIANGLES,
    WALL_LEAST_BODY_CHANGES,
    WALL_LEAST_BODY_CREST_DROPS,
    WALL_LEAST_BROKEN_BODY,
    WALL_LEAST_BROKEN_BODY_BREAKS,
    WALL_LOW_END_VALUES,
    WALL_LOW_RISE,
    WALL_RANDOM_SEEDS,
    WALL_SEAM_TOLERANCE,
    WALL_SECTION_LENGTHS,
    WALL_SEEDS,
    WALL_SPACINGS,
)
from tests.wall_support import (
    edge_vertices,
    height_over_the_top,
    open_edges,
    quarry_walls,
    triangle_areas,
    volume,
    wall_line,
    wall_section,
    wall_span,
    welded,
)


def assert_solid(mesh: WallMesh) -> None:
    for values in (mesh.vertices, mesh.normals, mesh.uvs, mesh.styles, mesh.crest_depths):
        assert bool(np.all(np.isfinite(values))) is True
    assert 0 == open_edges(welded(mesh)[1])
    assert bool(np.min(triangle_areas(mesh)) > WALL_DEGENERATE_AREA) is True
    assert volume(mesh) > 0.0
    np.testing.assert_allclose(1.0, np.linalg.norm(mesh.normals, axis=1))


def assert_section(section: WallSection, walls: QuarryWalls) -> None:
    counts = [len(lod.triangles) for lod in section.lods]
    for lod in section.lods:
        assert_solid(lod)
    assert sorted(counts, reverse=True) == counts
    assert bool(all(count <= limit for count, limit in zip(counts, walls.triangles, strict=True))) is True


def lean(angle_degrees: float) -> float:
    return 0.0 if angle_degrees == 90.0 else 1.0 / math.tan(math.radians(angle_degrees))


@pytest.mark.parametrize("spacing", WALL_SPACINGS)
@pytest.mark.parametrize("length", WALL_SECTION_LENGTHS)
def test_build_gives_closed_lods_at_every_section_length_and_spacing(length: float, spacing: float) -> None:
    walls = quarry_walls(spacing=spacing)

    assert_section(wall_section(walls, wall_line(), wall_span(5.0, 5.0 + length)), walls)


@pytest.mark.parametrize("angle", WALL_FACE_ANGLES)
@pytest.mark.parametrize("height", WALL_FACE_HEIGHTS)
def test_build_gives_closed_lods_at_every_height_and_angle(height: float, angle: float) -> None:
    walls = quarry_walls()

    assert_section(wall_section(walls, wall_line(height, lean(angle)), wall_span(5.0, 35.0)), walls)


@pytest.mark.parametrize("changes", WALL_EDGE_VALUES)
def test_build_gives_closed_lods_at_the_limits_of_every_value(changes: dict[str, float]) -> None:
    walls = quarry_walls(**changes)

    assert_section(wall_section(walls, wall_line(), wall_span(5.0, 35.0)), walls)


@pytest.mark.parametrize("changes", WALL_LOW_END_VALUES)
def test_build_rejects_a_low_wall_that_the_tuck_and_the_crest_drop_use_up(changes: dict[str, float]) -> None:
    walls = quarry_walls(**changes)

    with pytest.raises(LayoutFormatError, match=r"^layout\.walls: the wall is -?\d+\.\d\d m high from foot to top"):
        wall_section(walls, wall_line(WALL_LOW_RISE), wall_span(5.0, 35.0))


def test_build_takes_a_wall_down_to_a_tenth_of_a_metre_more_than_the_crest_drop() -> None:
    accepted, rejected = (
        quarry_walls(**WALL_LEAST_BODY_CHANGES, crest_drop=drop) for drop in WALL_LEAST_BODY_CREST_DROPS
    )

    assert_section(wall_section(accepted, wall_line(WALL_LOW_RISE), wall_span(5.0, 35.0)), accepted)
    with pytest.raises(LayoutFormatError, match=r"m high from foot to top at station 4\.5 m, must be at least 1\.01 m"):
        wall_section(rejected, wall_line(WALL_LOW_RISE), wall_span(5.0, 35.0))


def test_build_takes_a_wall_down_to_a_tenth_of_a_metre_more_than_the_drop_and_the_broken_crest() -> None:
    accepted, rejected = (
        quarry_walls(**WALL_LEAST_BROKEN_BODY, crest_break=depth) for depth in WALL_LEAST_BROKEN_BODY_BREAKS
    )

    assert_section(wall_section(accepted, wall_line(WALL_LOW_RISE), wall_span(5.0, 35.0)), accepted)
    with pytest.raises(LayoutFormatError, match=r"must be at least 2\.01 m: raise foot_depth, .* or crest_break$"):
        wall_section(rejected, wall_line(WALL_LOW_RISE), wall_span(5.0, 35.0))


def test_build_spaces_the_back_columns_closer_in_the_near_lods() -> None:
    walls = quarry_walls(spacing=WALL_GAME_SPACING, triangles=WALL_GAME_TRIANGLES, crest_break=0.0)

    section = wall_section(walls, wall_line(), wall_span(0.0, 32.0, WallRun(*WALL_CREST_RUN)))

    for lod, spacing in zip(section.lods, WALL_BACK_SPACINGS, strict=True):
        behind = np.all(lod.normals[:, 2:] == 0.0, axis=1) & (lod.crest_depths == 0.0)
        assert np.max(np.diff(np.unique(lod.uvs[behind, 0]))) == pytest.approx(spacing)


@pytest.mark.parametrize(("rise", "start", "changes"), WALL_CREST_STEPS)
def test_build_gives_closed_lods_where_a_block_steps_back_under_the_crest(
    rise: float, start: float, changes: dict[str, float]
) -> None:
    walls = quarry_walls(spacing=WALL_GAME_SPACING, triangles=WALL_GAME_TRIANGLES, **changes)

    section = wall_section(
        walls,
        wall_line(rise, WALL_GAME_LEAN),
        wall_span(start, start + WALL_CREST_LENGTH, WallRun(*WALL_CREST_RUN)),
    )

    assert_section(section, walls)
    assert height_over_the_top(section.lods[0], WALL_CREST_OVERLAP) <= WALL_CREST_LIMIT


@pytest.mark.parametrize("seed", range(WALL_CREST_SEEDS))
def test_build_keeps_the_rock_under_the_sloping_top_for_random_walls(seed: int) -> None:
    random = np.random.default_rng(seed)
    walls = quarry_walls(
        seed=int(random.integers(-(10**9), 10**9)),
        spacing=WALL_GAME_SPACING,
        triangles=WALL_GAME_TRIANGLES,
        crest_noise=float(random.uniform(0.0, 1.0)),
        crest_drop=float(random.uniform(0.1, 1.0)),
        crest_break=float(random.uniform(0.0, 1.0)),
        crest_block=float(np.exp(random.uniform(np.log(0.2), np.log(30.0)))),
    )
    start = float(random.uniform(*WALL_CREST_RUN)) - WALL_CREST_LENGTH
    line = wall_line(float(random.uniform(4.0, 20.0)), WALL_GAME_LEAN)
    span = wall_span(max(start, 0.0), max(start, 0.0) + WALL_CREST_LENGTH, WallRun(*WALL_CREST_RUN))

    assert height_over_the_top(wall_section(walls, line, span).lods[0], WALL_CREST_OVERLAP) <= WALL_CREST_LIMIT


@pytest.mark.parametrize("seed", range(WALL_RANDOM_SEEDS))
def test_build_gives_closed_lods_for_random_walls(seed: int) -> None:
    random = np.random.default_rng(seed)
    walls = quarry_walls(
        seed=int(random.integers(-(10**9), 10**9)),
        stand_off=float(random.uniform(0.0, 1.0)),
        depth=float(random.uniform(0.1, 1.5)),
        crest_noise=float(random.uniform(0.0, 1.0)),
        crest_drop=float(random.uniform(0.0, 0.8)),
        crest_break=float(random.uniform(0.0, 0.8)),
        crest_block=float(np.exp(random.uniform(np.log(0.2), np.log(30.0)))),
        end_taper=float(random.uniform(0.0, 15.0)),
        style_blend=float(random.uniform(0.1, 60.0)),
    )
    start = float(random.uniform(0.0, 500.0))
    line = wall_line(float(random.uniform(2.0, 40.0)), lean(float(random.uniform(60.0, 89.0))))

    assert_section(wall_section(walls, line, wall_span(start, start + float(random.uniform(10.0, 60.0)))), walls)


@pytest.mark.parametrize("seed", WALL_SEEDS)
def test_build_meets_the_next_section_at_the_same_vertices_in_every_lod(seed: int) -> None:
    walls, line = quarry_walls(seed=seed), wall_line()
    run = WallRun(0.0, 90.0)

    first, second = (wall_section(walls, line, wall_span(start, start + 30.0, run)) for start in (30.0, 60.0))

    for before, after in zip(first.lods, second.lods, strict=True):
        np.testing.assert_array_equal(edge_vertices(before, float(np.max(before.uvs[:, 0]))), edge_vertices(after, 0.0))


def test_build_closes_an_unbroken_wall_onto_its_own_start() -> None:
    walls, line = quarry_walls(), wall_line()
    run = WallRun(0.0, line.length(), True)
    edges = np.linspace(run.start, run.end, 20)

    first = wall_section(walls, line, wall_span(float(edges[0]), float(edges[1]), run))
    last = wall_section(walls, line, wall_span(float(edges[-2]), float(edges[-1]), run))

    for before, after in zip(last.lods, first.lods, strict=True):
        np.testing.assert_allclose(
            edge_vertices(before, float(np.max(before.uvs[:, 0]))),
            edge_vertices(after, 0.0),
            atol=WALL_SEAM_TOLERANCE,
        )


def test_build_is_the_same_for_the_same_seed_and_differs_for_another() -> None:
    first, again, other = (
        wall_section(quarry_walls(seed=seed), wall_line(), wall_span(5.0, 35.0)).lods[0] for seed in (7, 7, 8)
    )

    np.testing.assert_array_equal(first.vertices, again.vertices)
    np.testing.assert_array_equal(first.triangles, again.triangles)
    assert np.array_equal(first.vertices, other.vertices) is False


def test_build_names_the_styles_that_show_on_the_section() -> None:
    walls = quarry_walls(style_blend=10.0)
    quarter = wall_line().length() / 4.0

    found = [
        wall_section(walls, wall_line(), wall_span(start, start + 10.0)).styles
        for start in (0.0, quarter, 2.0 * quarter, 27.0)
    ]

    assert [("sawn",), ("blasted",), ("weathered",), ("blasted", "sawn")] == found
