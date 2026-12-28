import dataclasses

import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.faces.ramp_face_lines import CutLip
from quarrygen.services.faces.wall_lines import cut_lips, wall_lines
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, RampBench, Roads, Terrace
from tests.constants.roads import RAMP_BENCH

WALL_LINES = "quarrygen.services.faces.wall_lines"


@pytest.fixture
def benched_layout(quarry_layout: QuarryLayout, terrace: Terrace, roads: Roads) -> QuarryLayout:
    benched = dataclasses.replace(roads, ramp_bench=RampBench(*RAMP_BENCH))
    return dataclasses.replace(quarry_layout, terrace=terrace, roads=benched)


def test_wall_lines_are_the_surveyed_faces_without_benches(
    benched_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    surveyor = mocker.patch(f"{WALL_LINES}.FaceLineSurveyor")
    surveyor.return_value.survey.side_effect = lambda face: f"face {face}"

    assert ("face 0", "face 1") == wall_lines(benched_layout, mocker.MagicMock(), mocker.MagicMock(benches=()))


def test_wall_lines_replace_a_benched_face_by_its_spiral(
    benched_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    surveyor = mocker.patch(f"{WALL_LINES}.FaceLineSurveyor")
    surveyor.return_value.survey.side_effect = lambda face: f"face {face}"
    ramp_lines = mocker.patch(f"{WALL_LINES}.RampFaceLines")
    bench = mocker.MagicMock(face=LOWER_FACE_INDEX)

    result = wall_lines(benched_layout, mocker.MagicMock(), mocker.MagicMock(benches=(bench,)))

    ramp_lines.return_value.spiral.assert_called_once_with("face 1", bench)
    assert RAMP_BENCH[2] == ramp_lines.call_args.args[3]
    assert ("face 0", ramp_lines.return_value.spiral.return_value) == result


@pytest.mark.parametrize("missing", ["terrace", "roads"])
def test_wall_lines_need_the_terrace_and_the_roads(
    missing: str, benched_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    surveyor = mocker.patch(f"{WALL_LINES}.FaceLineSurveyor")
    without = {
        "terrace": dataclasses.replace(benched_layout, terrace=None),
        "roads": dataclasses.replace(benched_layout, roads=None),
    }

    with pytest.raises(LayoutFormatError, match=rf"^layout\.{missing}: missing$"):
        wall_lines(without[missing], mocker.MagicMock(), mocker.MagicMock(benches=(mocker.MagicMock(face=0),)))
    assert (missing == "terrace") is not surveyor.called


def test_cut_lips_are_empty_without_benches(benched_layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> None:
    assert () == cut_lips(benched_layout, mocker.MagicMock(), mocker.MagicMock(benches=()))


def test_cut_lips_leave_out_a_lip_too_short_for_an_edge(
    benched_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    mocker.patch(f"{WALL_LINES}.FaceLineSurveyor")
    ramp_lines = mocker.patch(f"{WALL_LINES}.RampFaceLines")
    lips = [CutLip(UPPER_FACE_INDEX, np.zeros((count, 2)), True, 0.0) for count in (0, 1, 2)]
    ramp_lines.return_value.cut_lip.side_effect = lips
    benches = tuple(mocker.MagicMock(face=0) for _ in lips)

    assert (lips[2],) == cut_lips(benched_layout, mocker.MagicMock(), mocker.MagicMock(benches=benches))
