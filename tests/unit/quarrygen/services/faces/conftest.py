import pytest

from quarrygen.services.faces.face_lines import FaceLine
from tests.constants.faces import FACE_CIRCLE_LIP_RADIUS, FACE_CIRCLE_RISE, FACE_CIRCLE_TOE_RADIUS
from tests.face_circle import circle_face_line


@pytest.fixture
def face_line() -> FaceLine:
    return circle_face_line(FACE_CIRCLE_TOE_RADIUS, FACE_CIRCLE_LIP_RADIUS, FACE_CIRCLE_RISE)
