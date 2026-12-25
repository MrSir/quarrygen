import numpy as np

from quarrygen.services.geometry.tiles import tile_members
from tests.constants.layout import RANDOM_POINT_COUNT, RANDOM_SEED


def test_tile_members_groups_the_points_of_each_tile_in_order() -> None:
    keys = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 0.0], [1.0, 0.0], [2.0, -2.0]])

    assert [[0, 2], [1, 3], [4]] == [members.tolist() for members in tile_members(keys)]


def test_tile_members_lists_every_point_once() -> None:
    keys = np.floor(np.random.default_rng(RANDOM_SEED).uniform(-3.0, 3.0, size=(RANDOM_POINT_COUNT, 2)))

    np.testing.assert_array_equal(np.arange(RANDOM_POINT_COUNT), np.sort(np.concatenate(tile_members(keys))))
