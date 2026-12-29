import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.walls.quarry_walls import QuarryWallBuilder
from quarrygen.services.walls.wall_runs import WallRun, WallSpan
from tests.constants.faces import FACE_CIRCLE_CENTRE
from tests.wall_support import quarry_walls, wall_line

UPPER = WallSpan("Upper01", UPPER_FACE_INDEX, WallRun(0.0, 30.0), 0.0, 30.0)
LOWER = WallSpan("Lower01", LOWER_FACE_INDEX, WallRun(0.0, 20.0), 0.0, 20.0)


def wall_builder(mocker: pytest_mock.MockerFixture, spans: tuple[tuple[WallSpan, ...], ...]) -> QuarryWallBuilder:
    planner = mocker.MagicMock()
    planner.spans.side_effect = lambda _, face: iter(spans[face])
    return QuarryWallBuilder(quarry_walls(), (wall_line(8.0), wall_line(20.0)), np.asarray(FACE_CIRCLE_CENTRE), planner)


def test_runs_name_every_run_once_in_wall_order(mocker: pytest_mock.MockerFixture) -> None:
    long = WallRun(0.0, 60.0)
    first, second = WallSpan("Upper01", UPPER_FACE_INDEX, long, 0.0, 30.0), WallSpan("Upper02", 0, long, 30.0, 60.0)
    lower = WallSpan("Lower01", LOWER_FACE_INDEX, long, 0.0, 60.0)

    assert ((UPPER_FACE_INDEX, long), (LOWER_FACE_INDEX, long)) == wall_builder(
        mocker, ((first, second), (lower,))
    ).runs()


def test_runs_are_empty_without_walls(mocker: pytest_mock.MockerFixture) -> None:
    assert () == wall_builder(mocker, ((), ())).runs()


@pytest.mark.parametrize("face", [UPPER_FACE_INDEX, LOWER_FACE_INDEX])
def test_foot_is_the_foot_of_the_wall_on_that_face(face: int, mocker: pytest_mock.MockerFixture) -> None:
    surfaces = mocker.patch("quarrygen.services.walls.quarry_walls.WallSurfaceBuilder")
    builder = wall_builder(mocker, ((), ()))
    run, stations = WallRun(0.0, 30.0), np.array([1.0, 2.0])

    foot = builder.foot(face, run, stations)

    assert [8.0, 20.0][face] == surfaces.call_args.args[1].highest_rise()
    surfaces.return_value.foot.assert_called_once_with(run, stations)
    assert surfaces.return_value.foot.return_value == foot


def test_sections_build_every_span_on_its_own_face(mocker: pytest_mock.MockerFixture) -> None:
    lines = (wall_line(8.0), wall_line(20.0))
    planner = mocker.MagicMock()
    planner.spans.side_effect = lambda _, face: iter(((UPPER,), (LOWER,))[face])

    builder = QuarryWallBuilder(quarry_walls(), lines, np.asarray(FACE_CIRCLE_CENTRE), planner)
    sections = tuple(builder.sections())

    assert (UPPER, LOWER) == builder.spans()
    assert ["Upper01", "Lower01"] == [section.name for section in sections]
    heights = [float(np.max(section.lods[0].vertices[:, 2])) for section in sections]
    assert [pytest.approx(8.0, abs=0.5), pytest.approx(20.0, abs=0.5)] == heights
