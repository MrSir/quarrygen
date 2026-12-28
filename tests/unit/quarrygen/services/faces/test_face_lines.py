import numpy as np
import pytest

from quarrygen.services.faces.face_lines import FaceLine
from tests.constants.faces import FACE_CIRCLE_LIP_RADIUS, FACE_CIRCLE_RISE, FACE_CIRCLE_TOE_RADIUS


def test_length_is_the_length_of_the_toe_line(face_line: FaceLine) -> None:
    assert 2.0 * np.pi * FACE_CIRCLE_TOE_RADIUS == pytest.approx(face_line.length(), rel=1e-4)


def test_at_wraps_the_station_round_the_line(face_line: FaceLine) -> None:
    np.testing.assert_allclose(face_line.at(face_line.toe, -5.0), face_line.at(face_line.toe, face_line.length() - 5.0))


def test_at_interpolates_a_height(face_line: FaceLine) -> None:
    assert FACE_CIRCLE_RISE == pytest.approx(float(face_line.at(face_line.lip_heights, 12.3)))


def test_along_gives_the_last_point_at_the_full_length(face_line: FaceLine) -> None:
    line = FaceLine(
        face_line.toe[:100],
        face_line.lip[:100],
        face_line.inward[:100],
        face_line.toe_heights[:100],
        face_line.lip_heights[:100],
    )

    np.testing.assert_allclose(line.toe[-1:], line.along(line.toe, np.array([line.length()])))


def test_highest_rise_is_the_largest_height_from_toe_to_lip(face_line: FaceLine) -> None:
    lips = face_line.lip_heights + np.linspace(0.0, 4.0, len(face_line.lip_heights))
    line = FaceLine(face_line.toe, face_line.lip, face_line.inward, face_line.toe_heights, lips)

    assert FACE_CIRCLE_RISE + 4.0 == pytest.approx(line.highest_rise())


def test_lean_is_the_run_over_the_rise(face_line: FaceLine) -> None:
    assert (FACE_CIRCLE_LIP_RADIUS - FACE_CIRCLE_TOE_RADIUS) / FACE_CIRCLE_RISE == pytest.approx(face_line.lean())
