from typing import Any

import numpy as np
import pytest_mock

from quarrygen.services.roads.road_carver import GridWindow
from tests.constants.build import SHAPE
from tests.constants.features import FEATURE_CLASSES, FEATURES


def road_mask() -> Any:
    mask = np.zeros(SHAPE, dtype=np.bool_)
    mask[2, 3] = True
    return mask


def berm_gap_factors() -> Any:
    return np.linspace(0.0, 1.0, SHAPE[0] * SHAPE[1]).reshape(SHAPE)


def scree_window() -> GridWindow:
    return GridWindow(slice(0, 2), slice(1, 3), np.zeros((2, 2, 2)))


def patched_classes(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    patched: dict[str, Any] = {name: mocker.patch(f"{FEATURES}.{name}") for name in FEATURE_CLASSES}
    patched["SpoilHeapFeature"].side_effect = lambda heap, *_: ("heap", heap.name)
    patched["gaps"] = [mocker.MagicMock(), mocker.MagicMock()]
    patched["gaps"][0].factor.return_value = berm_gap_factors()
    patched["BermGaps"].side_effect = patched["gaps"]
    return patched


def collaborators(mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    parts = {name: mocker.MagicMock() for name in ("terrain", "windows", "top_edge", "distance")}
    parts["windows"].around.return_value = scree_window()
    parts["top_edge"].section.return_value.near.return_value = np.ones((2, 2), dtype=np.bool_)
    return parts
