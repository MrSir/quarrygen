import dataclasses
from unittest.mock import MagicMock

import pytest
import pytest_mock

from quarrygen.services.layout.quarry_layout import (
    Features,
    PlayableBounds,
    QuarryLayout,
    Roads,
    Terrace,
)
from tests.constants.features import FEATURE_SET_COLLABORATORS, FEATURES


@pytest.fixture
def features_layout(
    quarry_layout: QuarryLayout, terrace: Terrace, roads: Roads, features: Features, playable_bounds: PlayableBounds
) -> QuarryLayout:
    return dataclasses.replace(
        quarry_layout, terrace=terrace, roads=roads, features=features, playable_bounds=playable_bounds
    )


@pytest.fixture
def collaborators(mocker: pytest_mock.MockerFixture) -> dict[str, MagicMock]:
    return {name: mocker.patch(f"{FEATURES}.{name}") for name in FEATURE_SET_COLLABORATORS}
