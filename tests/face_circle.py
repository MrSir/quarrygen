import numpy as np

from quarrygen.services.faces.face_lines import FaceLine
from tests.constants.faces import FACE_CIRCLE_CENTRE, FACE_CIRCLE_VERTICES


def circle_face_line(toe_radius: float, lip_radius: float, rise: float) -> FaceLine:
    angles = np.linspace(0.0, 2.0 * np.pi, FACE_CIRCLE_VERTICES + 1)
    angles[-1] = 0.0
    radial = np.column_stack((np.cos(angles), np.sin(angles)))
    inward = -radial if toe_radius < lip_radius else radial
    return FaceLine(
        np.asarray(FACE_CIRCLE_CENTRE + toe_radius * radial),
        np.asarray(FACE_CIRCLE_CENTRE + lip_radius * radial),
        np.asarray(inward),
        np.zeros(len(angles)),
        np.full(len(angles), rise),
    )
