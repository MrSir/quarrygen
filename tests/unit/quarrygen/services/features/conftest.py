import dataclasses

import pytest

from quarrygen.services.layout.quarry_layout import (
    Features,
    PlayableBounds,
    QuarryLayout,
    Roads,
    Terrace,
)


@pytest.fixture
def features_layout(
    quarry_layout: QuarryLayout, terrace: Terrace, roads: Roads, features: Features, playable_bounds: PlayableBounds
) -> QuarryLayout:
    return dataclasses.replace(
        quarry_layout, terrace=terrace, roads=roads, features=features, playable_bounds=playable_bounds
    )
