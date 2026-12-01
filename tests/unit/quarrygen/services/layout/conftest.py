from typing import Any

import pytest

from quarrygen.services.layout.quarry_layout import MapSize, QuarryLayout
from tests.constants import UNIT_SQUARE_MAP_SIZE


@pytest.fixture
def layout_data() -> dict[str, Any]:
    return {
        "format_version": 1,
        "map": {"size": list(UNIT_SQUARE_MAP_SIZE)},
        "outline": {"points": [[100.0, 100.0], [900.0, 100.0], [900.0, 900.0], [100.0, 900.0]]},
    }


@pytest.fixture
def quarry_layout() -> QuarryLayout:
    return QuarryLayout(
        MapSize(*UNIT_SQUARE_MAP_SIZE),
        ((100.0, 100.0), (900.0, 100.0), (900.0, 900.0), (100.0, 900.0)),
    )
