import pytest

from quarrygen.services.layout.quarry_layout import MapSize, Point2
from tests.constants import UNIT_SQUARE_MAP_SIZE


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((500.0, 500.0), True),
        ((0.0, 0.0), True),
        ((1000.0, 1000.0), True),
        ((0.0, 1000.0), True),
        ((-0.1, 500.0), False),
        ((500.0, -0.1), False),
        ((1000.1, 500.0), False),
        ((500.0, 1000.1), False),
    ],
)
def test_map_size_contains(point: Point2, expected: bool) -> None:
    assert expected is MapSize(*UNIT_SQUARE_MAP_SIZE).contains(point)
