import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.faces.ramp_face_lines import CutLip
from quarrygen.services.features.ramp_edge_depths import CutEdge, CutStartGaps, RampEdgeDepths
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.profile.terrace_profile import EdgeDepths
from quarrygen.services.roads.road_carver import GridWindows
from tests.constants.features import FEATURE_GRID_SHAPE
from tests.constants.layout import FLOAT_TOLERANCE

LIP = np.array([[10.0, 20.0], [30.0, 20.0], [50.0, 20.0]])
REACH = 8.0
BARE = -100.0


def cut(clockwise: bool = False, face: int = UPPER_FACE_INDEX, points: FloatArray = LIP) -> CutEdge:
    return CutEdge(CutLip(face, points, clockwise, 3.0))


@pytest.mark.parametrize("clockwise", [False, True])
def test_deepen_measures_the_depth_past_the_lip_on_the_pit_side(clockwise: bool) -> None:
    pit_side = -1.0 if clockwise else 1.0
    offsets = np.array([-7.0, -2.0, 0.0, 2.0, 7.0])
    points = np.column_stack([np.full(5, 25.0), 20.0 + offsets])

    np.testing.assert_allclose(
        pit_side * offsets, cut(clockwise).deepen(points, np.full(5, BARE), REACH), atol=FLOAT_TOLERANCE
    )


def test_deepen_never_makes_a_depth_smaller() -> None:
    points = np.array([[25.0, 22.0], [25.0, 18.0]])

    np.testing.assert_allclose([5.0, 5.0], cut().deepen(points, np.full(2, 5.0), REACH))


def test_deepen_leaves_points_out_of_reach_or_past_the_ends_alone() -> None:
    points = np.array([[25.0, 29.0], [5.0, 21.0], [55.0, 21.0], [10.0, 21.0]])

    np.testing.assert_array_equal(BARE, cut().deepen(points, np.full(4, BARE), REACH))


def test_start_gap_is_clear_round_the_start_and_fades_over_the_taper() -> None:
    gaps = CutStartGaps((cut(),), 4.0, 6.0, GridWindows(FEATURE_GRID_SHAPE))

    factor = gaps.factor(FEATURE_GRID_SHAPE)

    np.testing.assert_allclose([0.0, 0.0, 0.5, 1.0, 1.0], factor[20, [10, 14, 17, 20, 40]], atol=FLOAT_TOLERANCE)
    np.testing.assert_allclose(factor[20, 10:20], factor[20:30, 10], atol=FLOAT_TOLERANCE)


def test_start_gaps_of_several_cuts_take_the_smaller_factor_and_none_give_ones() -> None:
    windows = GridWindows(FEATURE_GRID_SHAPE)
    other = cut(points=LIP + 6.0)

    both = CutStartGaps((cut(), other), 4.0, 6.0, windows).factor(FEATURE_GRID_SHAPE)

    singles = [CutStartGaps((edge,), 4.0, 6.0, windows).factor(FEATURE_GRID_SHAPE) for edge in (cut(), other)]
    np.testing.assert_array_equal(np.minimum(*singles), both)
    np.testing.assert_array_equal(1.0, CutStartGaps((), 4.0, 6.0, windows).factor(FEATURE_GRID_SHAPE))


@pytest.mark.parametrize("distances", [None, np.array([-3.0])])
@pytest.mark.parametrize("face", [UPPER_FACE_INDEX, LOWER_FACE_INDEX])
def test_edge_depths_deepen_only_the_face_of_the_cut(
    face: int, distances: FloatArray | None, mocker: pytest_mock.MockerFixture
) -> None:
    terrain = mocker.MagicMock()
    terrain.edge_depths.return_value = EdgeDepths(np.array([BARE]), np.array([BARE]))
    points = np.array([[25.0, 22.0]])

    result = RampEdgeDepths(terrain, (cut(face=face),), REACH).edge_depths(points, distances)

    terrain.edge_depths.assert_called_once_with(points, distances)
    terrain.outline_distances.assert_not_called()
    assert [2.0, BARE] == pytest.approx([float(result.face(face)[0]), float(result.face(1 - face)[0])])


@pytest.mark.parametrize("distances", [None, np.zeros(3)])
def test_evaluate_is_the_terrain(distances: FloatArray | None, mocker: pytest_mock.MockerFixture) -> None:
    terrain = mocker.MagicMock()

    result = RampEdgeDepths(terrain, (), REACH).evaluate(LIP, distances)

    assert terrain.evaluate.return_value == result
    terrain.evaluate.assert_called_once_with(LIP, distances)
    terrain.outline_distances.assert_not_called()


def test_outline_distances_are_the_terrain_ones(mocker: pytest_mock.MockerFixture) -> None:
    terrain = mocker.MagicMock()

    result = RampEdgeDepths(terrain, (), REACH).outline_distances(LIP)

    assert terrain.outline_distances.return_value == result
    terrain.outline_distances.assert_called_once_with(LIP)
