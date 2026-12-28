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
