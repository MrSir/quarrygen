import dataclasses
from typing import Any

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.walls.wall_runs import WallRun
from quarrygen.services.walls.wall_surface import WallSurface
from tests.constants.faces import FACE_CIRCLE_CENTRE
from tests.constants.walls import (
    CREST_LEVEL_COLUMNS,
    WALL_CIRCLE_LEAN,
    WALL_CIRCLE_RADIUS,
    WALL_CIRCLE_RISE,
    WALL_EDGE_VALUES,
    WALL_SEEDS,
    WALL_TIGHT_RADIUS,
)
from tests.face_circle import circle_face_line
from tests.wall_support import quarry_walls, surface_builder, wall_line, wall_span

ROWS, COLUMNS = 64, 64
WALL_ROUNDING = 1e-9


def surface(run: WallRun | None = None, **changes: Any) -> WallSurface:
    return surface_builder(quarry_walls(**changes), wall_line()).build(wall_span(20.0, 50.0, run), ROWS, COLUMNS)


def middle_of_a_long_run(**changes: Any) -> WallSurface:
    return surface(WallRun(0.0, 500.0), **changes)


def reach(result: WallSurface) -> FloatArray:
    radii = np.linalg.norm(result.points[..., :2] - FACE_CIRCLE_CENTRE, axis=-1)
    climbed = np.clip(result.points[..., 2] / WALL_CIRCLE_RISE, None, 1.0)
    return np.asarray(WALL_CIRCLE_RADIUS + WALL_CIRCLE_LEAN * WALL_CIRCLE_RISE * climbed - radii, dtype=np.float64)


@pytest.mark.parametrize("seed", WALL_SEEDS)
def test_build_keeps_the_rock_between_the_stand_off_and_twice_the_depth_beyond_it(seed: int) -> None:
    walls = quarry_walls()

    found = reach(middle_of_a_long_run(seed=seed))

    assert bool(np.min(found) >= walls.stand_off - 0.01) is True
    assert bool(np.max(found) <= walls.stand_off + 2.0 * walls.depth + 0.01) is True


def test_build_runs_from_the_foot_depth_to_the_crest_noise_above_the_lip() -> None:
    heights = middle_of_a_long_run(crest_noise=0.5, crest_break=0.0).points[..., 2]

    np.testing.assert_allclose(-1.0, heights[0])
    assert bool(np.all((heights[-1] >= WALL_CIRCLE_RISE) & (heights[-1] <= WALL_CIRCLE_RISE + 1.0))) is True


def test_build_tucks_both_ends_of_a_run_into_the_ground() -> None:
    found = surface()

    np.testing.assert_allclose(-1.0, reach(found)[1:-1, [0, -1]], atol=0.01)
    np.testing.assert_allclose(WALL_CIRCLE_RISE - 1.0, found.points[-1, [0, -1], 2])


def test_build_gives_the_depth_below_the_crest_and_metres_along_and_up() -> None:
    found, whole = middle_of_a_long_run(), middle_of_a_long_run(crest_break=0.0)

    np.testing.assert_allclose(whole.points[-1, :, 2] - found.points[..., 2], found.crest_depths, atol=1e-9)
    np.testing.assert_allclose(np.linspace(0.0, 30.0, COLUMNS + 1), found.uvs[0, :, 0], atol=1e-9)
    np.testing.assert_allclose(found.points[..., 2], found.uvs[..., 1])


@pytest.mark.parametrize("seed", WALL_SEEDS)
def test_build_breaks_blocks_out_of_the_top_edge_and_leaves_the_foot(seed: int) -> None:
    found = middle_of_a_long_run(seed=seed, crest_break=1.0)
    whole = middle_of_a_long_run(seed=seed, crest_break=0.0)

    drops = whole.points[..., 2] - found.points[..., 2]

    assert bool(np.all((drops >= -WALL_ROUNDING) & (drops <= 1.0))) is True
    assert np.max(drops[-1]) > 0.3
    assert len(np.unique(np.round(drops[-1], 6))) > 2
    np.testing.assert_allclose(0.0, drops[whole.crest_depths > 2.5], atol=WALL_ROUNDING)
    assert bool(np.all(np.diff(found.points[..., 2], axis=0) > 0.0)) is True


def test_build_lowers_the_back_of_the_top_by_the_drop_and_the_break_away_from_the_ends() -> None:
    found = middle_of_a_long_run(crest_drop=0.5, crest_break=0.4)
    whole = middle_of_a_long_run(crest_drop=0.5, crest_break=0.0)

    np.testing.assert_allclose(whole.points[-1, :, 2] - 0.9, found.back[-1, :, 2])
    np.testing.assert_allclose(whole.back[0], found.back[0])


def test_build_keeps_the_broken_top_level_next_to_a_section_edge() -> None:
    found = middle_of_a_long_run(crest_break=1.0, crest_block=0.2)
    drops = found.crest_depths[-1]

    np.testing.assert_allclose(drops[0], drops[:CREST_LEVEL_COLUMNS], atol=WALL_ROUNDING)
    np.testing.assert_allclose(drops[-1], drops[-CREST_LEVEL_COLUMNS:], atol=WALL_ROUNDING)


def test_build_leaves_the_top_whole_at_both_ends_of_a_run() -> None:
    np.testing.assert_allclose(0.0, surface(crest_break=1.0).crest_depths[-1, [0, -1]], atol=WALL_ROUNDING)


@pytest.mark.parametrize("closed", [False, True])
@pytest.mark.parametrize("seed", WALL_SEEDS)
def test_foot_is_where_the_rock_meets_the_ground(seed: int, closed: bool) -> None:
    walls = quarry_walls(seed=seed, foot_depth=0.0)
    builder = surface_builder(walls, wall_line())
    run = WallRun(20.0, 50.0, closed)
    stations = np.linspace(run.start, run.end, COLUMNS + 1)

    foot = builder.foot(run, stations)

    built = builder.build(wall_span(run.start, run.end, run), ROWS, COLUMNS)
    np.testing.assert_allclose(built.points[0, :, :2], foot.points, atol=WALL_ROUNDING)
    np.testing.assert_allclose(built.outward, foot.outward, atol=WALL_ROUNDING)
    np.testing.assert_allclose(1.0, np.linalg.norm(foot.outward, axis=1))


def test_foot_of_no_stations_is_empty() -> None:
    foot = surface_builder(quarry_walls(), wall_line()).foot(WallRun(20.0, 50.0), np.empty(0))

    assert [(0, 2), (0, 2)] == [foot.points.shape, foot.outward.shape]


@pytest.mark.parametrize("changes", WALL_EDGE_VALUES)
def test_build_gives_unit_normals_that_face_out_of_the_rock(changes: dict[str, float]) -> None:
    found = surface(None, **changes)

    np.testing.assert_allclose(1.0, np.linalg.norm(found.normals, axis=-1))
    assert bool(np.all(np.sum(found.normals[..., :2] * found.outward, axis=-1) >= 0.0)) is True


@pytest.mark.parametrize("rise", [0.99, 40.01, float("nan"), float("inf")])
def test_build_rejects_a_wall_that_is_too_low_or_too_high(rise: float) -> None:
    line = wall_line()
    lips = np.array(line.lip_heights)
    lips[: len(lips) // 4] = rise
    builder = surface_builder(quarry_walls(), dataclasses.replace(line, lip_heights=lips))

    with pytest.raises(LayoutFormatError, match=r"^layout\.walls: a wall must be 1\.0 to 40\.0 m high"):
        builder.build(wall_span(20.0, 50.0), ROWS, COLUMNS)


def test_build_rejects_an_edge_that_bends_tighter_than_the_relief_is_deep() -> None:
    line = circle_face_line(WALL_TIGHT_RADIUS, WALL_TIGHT_RADIUS + 1.0, 4.0)

    with pytest.raises(LayoutFormatError, match=r"^layout\.walls: the wall folds over itself at station"):
        surface_builder(quarry_walls(), line).build(
            wall_span(0.0, line.length(), WallRun(0.0, line.length(), True)), ROWS, COLUMNS
        )
