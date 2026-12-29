import dataclasses

import numpy as np
import pytest

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.walls.wall_runs import WallGround, WallPlanner, WallRun
from tests.constants.faces import FACE_CIRCLE_CENTRE
from tests.constants.walls import WALL_CIRCLE_RADIUS, WALL_CIRCLE_RISE
from tests.wall_support import quarry_walls, wall_line

GRID_SIZE = 201
STATION_TOLERANCE = 1.5


def polar() -> tuple[FloatArray, FloatArray]:
    rows, columns = np.mgrid[0:GRID_SIZE, 0:GRID_SIZE]
    east, north = columns - FACE_CIRCLE_CENTRE[0], rows - FACE_CIRCLE_CENTRE[1]
    return np.hypot(east, north), np.degrees(np.arctan2(north, east))


def open_sector(low: float, high: float) -> BoolArray:
    radii, angles = polar()
    return np.asarray((radii > WALL_CIRCLE_RADIUS - 10.0) & (angles >= low) & (angles <= high))


def planner(open_ground: BoolArray, heights: FloatArray | None = None, clearance: float = 1.0) -> WallPlanner:
    ground = np.full(open_ground.shape, WALL_CIRCLE_RISE) if heights is None else heights
    return WallPlanner(quarry_walls(clearance=clearance), WallGround(open_ground, ground))


def closed_ground() -> BoolArray:
    return np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.bool_)


def station(angle: float) -> float:
    return WALL_CIRCLE_RADIUS * float(np.radians(angle % 360.0))


def test_fade_rises_from_zero_at_the_ends_to_one_over_the_taper() -> None:
    fade = WallRun(10.0, 50.0).fade(np.array([5.0, 10.0, 13.0, 16.0, 30.0, 47.0, 50.0]), 6.0)

    np.testing.assert_allclose([0.0, 0.0, 0.5, 1.0, 1.0, 0.5, 0.0], fade, atol=1e-12)


def test_fade_without_a_taper_steps_at_the_ends() -> None:
    np.testing.assert_array_equal([0.0, 1.0, 0.0], WallRun(10.0, 50.0).fade(np.array([10.0, 11.0, 50.0]), 0.0))


def test_fade_of_a_closed_run_is_one_everywhere() -> None:
    np.testing.assert_array_equal(1.0, WallRun(0.0, 50.0, True).fade(np.array([0.0, 25.0, 50.0]), 6.0))


@pytest.mark.parametrize("spacing", [0.5, 1.0, 2.0])
def test_ground_is_open_at_the_nearest_cell_and_clamps_to_the_grid(spacing: float) -> None:
    mask = np.zeros((3, 4), dtype=np.bool_)
    mask[2, 3] = True
    ground = WallGround(mask, np.zeros((3, 4)), spacing)
    points = spacing * np.array([[3.0, 2.0], [2.6, 1.6], [2.4, 2.0], [9.0, 9.0], [-5.0, -5.0]])

    np.testing.assert_array_equal([True, True, False, True, False], ground.is_open(points))


def test_ground_heights_are_sampled_at_the_spacing() -> None:
    ground = WallGround(np.zeros((2, 2), dtype=np.bool_), np.array([[0.0, 2.0], [4.0, 6.0]]), 2.0)

    np.testing.assert_allclose([3.0], ground.heights(np.array([[1.0, 1.0]])))


def test_runs_are_one_closed_loop_without_open_ground() -> None:
    assert (WallRun(0.0, wall_line().length(), True),) == planner(closed_ground()).runs(wall_line())


@pytest.mark.parametrize("clearance", [0.0, 5.0])
def test_runs_leave_a_gap_with_the_clearance_beside_open_ground(clearance: float) -> None:
    runs = planner(open_sector(80.0, 100.0), clearance=clearance).runs(wall_line())

    assert 1 == len(runs)
    assert station(100.0) + clearance == pytest.approx(runs[0].start, abs=STATION_TOLERANCE)
    assert station(80.0) - clearance + wall_line().length() == pytest.approx(runs[0].end, abs=STATION_TOLERANCE)
    assert runs[0].closed is False


def test_runs_split_at_every_gap_and_drop_a_run_shorter_than_its_two_tapers() -> None:
    ground = open_sector(20.0, 40.0) | open_sector(46.0, 60.0) | open_sector(-100.0, -90.0)

    runs = planner(ground).runs(wall_line())

    assert [station(60.0), station(270.0)] == [
        pytest.approx(run.start % wall_line().length(), abs=2.0 * STATION_TOLERANCE) for run in runs
    ]


def test_runs_are_empty_where_everything_is_open() -> None:
    assert () == planner(~closed_ground()).runs(wall_line())


def test_runs_skip_the_stretch_where_the_face_is_under_a_metre_high() -> None:
    line = wall_line()
    angles = np.linspace(0.0, 360.0, len(line.lip_heights))
    low = dataclasses.replace(line, lip_heights=np.where((angles > 80.0) & (angles < 100.0), 0.9, line.lip_heights))

    runs = planner(closed_ground()).runs(low)

    assert station(100.0) == pytest.approx(runs[0].start, abs=STATION_TOLERANCE)
    assert station(80.0) + line.length() == pytest.approx(runs[0].end, abs=STATION_TOLERANCE)


def test_runs_skip_the_stretch_where_the_ground_behind_the_lip_is_cut_away() -> None:
    _, angles = polar()
    cut = np.where((angles > 80.0) & (angles < 100.0), WALL_CIRCLE_RISE - 1.0, WALL_CIRCLE_RISE)

    runs = planner(closed_ground(), cut).runs(wall_line())

    assert station(100.0) == pytest.approx(runs[0].start, abs=2.0 * STATION_TOLERANCE)


@pytest.mark.parametrize(("face", "name"), [(UPPER_FACE_INDEX, "Upper"), (LOWER_FACE_INDEX, "Lower")])
def test_spans_cut_each_run_into_equal_numbered_sections_that_touch(face: int, name: str) -> None:
    ground = open_sector(80.0, 100.0) | open_sector(-100.0, -80.0)

    spans = tuple(planner(ground).spans(wall_line(), face))

    assert [f"{name}{number:02d}" for number in range(1, len(spans) + 1)] == [span.name for span in spans]
    assert {face} == {span.face for span in spans}
    for run in {span.run for span in spans}:
        sections = [span for span in spans if span.run == run]
        assert (run.start, run.end) == (sections[0].start, sections[-1].end)
        assert [span.end for span in sections[:-1]] == [span.start for span in sections[1:]]
        assert [pytest.approx(run.length() / len(sections))] * len(sections) == [s.end - s.start for s in sections]
        assert 30.0 == pytest.approx(run.length() / len(sections), rel=0.5)
