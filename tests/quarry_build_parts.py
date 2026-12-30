from typing import Any

import numpy as np
import pytest_mock

from quarrygen.services.build.quarry_build import QuarryBuilder, TerrainResult
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.roads.road_footprint import SurfaceArea
from tests.constants.build import SHAPE
from tests.constants.roads import ROAD_SURFACES
from tests.constants.terrain import COARSE_HEIGHT_SPACING


def area(name: str, cell: tuple[int, int] | None = None) -> SurfaceArea:
    mask = np.zeros(SHAPE, dtype=np.bool_)
    if cell is not None:
        mask[cell] = True
    return SurfaceArea(name, ROAD_SURFACES[0], mask)


def quarry_builder(layout: QuarryLayout, mocker: pytest_mock.MockerFixture) -> tuple[QuarryBuilder, dict[str, Any]]:
    parts = {"terrain": mocker.MagicMock(), "top_edge": mocker.MagicMock()}
    return QuarryBuilder(layout, parts["terrain"], parts["top_edge"], COARSE_HEIGHT_SPACING), parts


def terrain_result(mocker: pytest_mock.MockerFixture, areas: tuple[SurfaceArea, ...] = ()) -> TerrainResult:
    return TerrainResult(
        mocker.MagicMock(),
        (area("rim_road", (0, 0)),),
        (mocker.MagicMock(),),
        FeatureResult(np.zeros(SHAPE), areas),
        np.zeros(SHAPE),
    )
