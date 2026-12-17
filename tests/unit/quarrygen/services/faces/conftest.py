import numpy as np
import pytest

from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import CutFaces
from tests.constants import (
    CUT_FACE_CIRCLE_CENTRE,
    CUT_FACE_CIRCLE_GRID_SIZE,
    CUT_FACE_CIRCLE_LIP_RADIUS,
    CUT_FACE_CIRCLE_RISE,
    CUT_FACE_CIRCLE_TOE_RADIUS,
    CUT_FACE_CIRCLE_VERTICES,
    CUT_FACE_VALUES,
)


def circle_face_line(toe_radius: float, lip_radius: float, rise: float) -> FaceLine:
    angles = np.linspace(0.0, 2.0 * np.pi, CUT_FACE_CIRCLE_VERTICES + 1)
    angles[-1] = 0.0
    radial = np.column_stack((np.cos(angles), np.sin(angles)))
    inward = -radial if toe_radius < lip_radius else radial
    return FaceLine(
        np.asarray(CUT_FACE_CIRCLE_CENTRE + toe_radius * radial),
        np.asarray(CUT_FACE_CIRCLE_CENTRE + lip_radius * radial),
        np.asarray(inward),
        np.zeros(len(angles)),
        np.full(len(angles), rise),
    )


def circle_radii() -> FloatArray:
    rows, columns = np.mgrid[0:CUT_FACE_CIRCLE_GRID_SIZE, 0:CUT_FACE_CIRCLE_GRID_SIZE]
    return np.asarray(
        np.hypot(columns - CUT_FACE_CIRCLE_CENTRE[0], rows - CUT_FACE_CIRCLE_CENTRE[1]), dtype=np.float64
    )


@pytest.fixture
def face_line() -> FaceLine:
    return circle_face_line(CUT_FACE_CIRCLE_TOE_RADIUS, CUT_FACE_CIRCLE_LIP_RADIUS, CUT_FACE_CIRCLE_RISE)


@pytest.fixture
def face_ground() -> GridSampler:
    run = CUT_FACE_CIRCLE_LIP_RADIUS - CUT_FACE_CIRCLE_TOE_RADIUS
    heights = np.clip((circle_radii() - CUT_FACE_CIRCLE_TOE_RADIUS) / run, 0.0, 1.0) * CUT_FACE_CIRCLE_RISE
    return GridSampler(heights, 1.0)


@pytest.fixture
def cut_faces() -> CutFaces:
    return CutFaces(**CUT_FACE_VALUES)
