import numpy as np
import pytest
import pytest_mock

from quarrygen.constants import SPLINE_LENGTH_OVERSAMPLING
from quarrygen.services.forest.trail_paths import CurvedPaths
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from tests.constants.forest import CURVED_PATH_BULGE, CURVED_PATH_CORNERS, CURVED_PATH_SPACING, OPEN_SPLINE_BAD_POINTS
from tests.constants.layout import FLOAT_TOLERANCE

CORNERS = np.array(CURVED_PATH_CORNERS)


def curve(corners: FloatArray, mocker: pytest_mock.MockerFixture) -> FloatArray:
    paths = mocker.MagicMock()
    paths.spacing = CURVED_PATH_SPACING
    CurvedPaths(paths).polyline(corners)
    return np.asarray(paths.polyline.call_args.args[0], dtype=np.float64)


def test_polyline_hands_the_curve_to_the_paths_and_returns_their_result(mocker: pytest_mock.MockerFixture) -> None:
    paths = mocker.MagicMock()
    paths.spacing = CURVED_PATH_SPACING

    result = CurvedPaths(paths).polyline(CORNERS)

    assert paths.polyline.return_value is result


def test_the_curve_runs_from_the_first_corner_to_the_last_through_every_corner(
    mocker: pytest_mock.MockerFixture,
) -> None:
    path = curve(CORNERS, mocker)

    np.testing.assert_allclose(CORNERS[[0, -1]], path[[0, -1]], atol=FLOAT_TOLERANCE)
    assert [] == [
        corner.tolist() for corner in CORNERS if np.min(np.linalg.norm(path - corner, axis=1)) > FLOAT_TOLERANCE
    ]


def test_the_curve_is_sampled_much_finer_than_the_path_spacing(mocker: pytest_mock.MockerFixture) -> None:
    steps = np.linalg.norm(np.diff(curve(CORNERS, mocker), axis=0), axis=1)

    assert float(np.max(steps)) <= 2.0 * CURVED_PATH_SPACING / SPLINE_LENGTH_OVERSAMPLING


def test_the_curve_bends_away_from_the_straight_legs(mocker: pytest_mock.MockerFixture) -> None:
    path = curve(CORNERS, mocker)

    assert float(np.max(PolylineDistance(CORNERS).project(path, np.inf).distances)) > CURVED_PATH_BULGE


def test_repeated_corners_are_dropped(mocker: pytest_mock.MockerFixture) -> None:
    repeated = np.repeat(CORNERS, 2, axis=0)

    np.testing.assert_allclose(curve(CORNERS, mocker), curve(repeated, mocker), atol=FLOAT_TOLERANCE)


@pytest.mark.parametrize("points", [*OPEN_SPLINE_BAD_POINTS, ((1.0, 1.0), (1.0, 1.0))])
def test_polyline_rejects_fewer_than_two_distinct_or_non_finite_points(
    points: tuple[tuple[float, float], ...], mocker: pytest_mock.MockerFixture
) -> None:
    with pytest.raises(ValueError, match="at least 2 finite control points"):
        curve(np.array(points, dtype=np.float64).reshape(-1, 2), mocker)
