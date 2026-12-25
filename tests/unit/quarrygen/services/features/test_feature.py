import numpy as np

from quarrygen.services.features.feature import replace_window, window_area
from quarrygen.services.roads.road_carver import GridWindow
from tests.constants.features import FEATURE_GRID_SHAPE
from tests.constants.roads import ROAD_SURFACES

ROWS = slice(2, 4)
COLUMNS = slice(5, 8)


def window() -> GridWindow:
    return GridWindow(ROWS, COLUMNS, np.zeros((2, 3, 2)))


def test_window_area_places_the_local_mask_in_a_full_size_mask() -> None:
    local = np.array([[True, False, True], [False, True, False]])
    expected = np.zeros(FEATURE_GRID_SHAPE, dtype=np.bool_)
    expected[ROWS, COLUMNS] = local

    area = window_area("patch", ROAD_SURFACES[0], FEATURE_GRID_SHAPE, window(), local)

    assert ("patch", ROAD_SURFACES[0]) == (area.name, area.surface)
    np.testing.assert_array_equal(expected, area.mask)


def test_replace_window_replaces_only_the_window() -> None:
    heights = np.ones(FEATURE_GRID_SHAPE)
    local = np.full((2, 3), 5.0)
    expected = np.ones(FEATURE_GRID_SHAPE)
    expected[ROWS, COLUMNS] = local

    np.testing.assert_allclose(expected, replace_window(heights, window(), local))


def test_replace_window_leaves_the_given_heights_unchanged() -> None:
    heights = np.ones(FEATURE_GRID_SHAPE)

    replace_window(heights, window(), np.full((2, 3), 5.0))

    np.testing.assert_allclose(np.ones(FEATURE_GRID_SHAPE), heights)
