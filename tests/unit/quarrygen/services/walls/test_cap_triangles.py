import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray, Int64Array
from quarrygen.services.walls.cap_triangles import CapTriangulator
from tests.constants.walls import CAP_FLAT_AREA, CAP_POINT_LIMIT, CAP_SEEDS


def random_outlines(seed: int, shared_ends: bool) -> tuple[FloatArray, FloatArray]:
    random = np.random.default_rng(seed)
    outlines = []
    for lowest in (1.0, -2.0):
        inner = np.sort(random.random(random.integers(0, CAP_POINT_LIMIT))) * 10.0
        ends = (0.0, 10.0) if shared_ends else (-random.random() - 0.01, 10.0 + random.random())
        along = np.concatenate([[ends[0]], inner, [ends[1]]])
        outlines.append(np.column_stack([along, lowest + random.random(len(along))]))
    return outlines[0], outlines[1]


def signed_areas(places: FloatArray, triangles: Int64Array) -> FloatArray:
    corners = places[triangles]
    across, beyond = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    return np.asarray((across[:, 0] * beyond[:, 1] - across[:, 1] * beyond[:, 0]) / 2.0, dtype=np.float64)


def polygon_area(front: FloatArray, back: FloatArray) -> float:
    ring = np.concatenate([back, front[::-1]])
    following = np.roll(ring, -1, axis=0)
    return float(np.sum(ring[:, 0] * following[:, 1] - following[:, 0] * ring[:, 1]) / 2.0)


@pytest.mark.parametrize("shared_ends", [False, True])
@pytest.mark.parametrize("seed", range(CAP_SEEDS))
def test_triangles_fill_the_space_between_the_outlines_and_nothing_outside_it(seed: int, shared_ends: bool) -> None:
    front, back = random_outlines(seed, shared_ends)

    triangles = CapTriangulator(front, back).triangles()

    areas = signed_areas(np.concatenate([front, back]), triangles)
    assert len(front) + len(back) - 2 == len(triangles)
    assert bool(np.all(areas > 0.0)) is True
    assert polygon_area(front, back) == pytest.approx(float(np.sum(areas)))


@pytest.mark.parametrize("bend", [-1e-5, -2e-7, -1e-9, 1e-9, 2e-7, 1e-5])
def test_triangles_of_an_almost_straight_outline_are_never_flat(bend: float) -> None:
    along = np.linspace(0.0, 10.0, 6)
    heights = np.ones(6)
    heights[2:4] += (bend, -bend)
    front, back = np.column_stack([along, heights]), np.array([[8.0, -1.0], [11.0, -1.0]])

    areas = signed_areas(np.concatenate([front, back]), CapTriangulator(front, back).triangles())

    assert np.min(areas) > CAP_FLAT_AREA
    assert polygon_area(front, back) == pytest.approx(float(np.sum(areas)))


def test_triangles_of_an_outline_with_points_on_one_line_are_never_flat() -> None:
    along = np.linspace(0.0, 10.0, 6)
    front, back = np.column_stack([along, np.ones(6)]), np.column_stack([along[::5], -np.ones(2)])

    areas = signed_areas(np.concatenate([front, back]), CapTriangulator(front, back).triangles())

    assert bool(np.all(areas > 0.0)) is True
    assert 20.0 == pytest.approx(float(np.sum(areas)))
