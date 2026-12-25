import numpy as np
import pytest

from quarrygen.services.faces.face_lines import FaceLine
from tests.constants.cut_faces import CUT_FACE_CIRCLE_RISE, CUT_FACE_CIRCLE_TOE_RADIUS


def test_length_is_the_length_of_the_toe_line(face_line: FaceLine) -> None:
    assert 2.0 * np.pi * CUT_FACE_CIRCLE_TOE_RADIUS == pytest.approx(face_line.length(), rel=1e-4)


def test_at_wraps_the_station_round_the_line(face_line: FaceLine) -> None:
    np.testing.assert_allclose(face_line.at(face_line.toe, -5.0), face_line.at(face_line.toe, face_line.length() - 5.0))


def test_at_interpolates_a_height(face_line: FaceLine) -> None:
    assert CUT_FACE_CIRCLE_RISE == pytest.approx(float(face_line.at(face_line.lip_heights, 12.3)))
