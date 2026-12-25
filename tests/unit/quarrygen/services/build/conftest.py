import dataclasses

import pytest

from quarrygen.services.layout.quarry_layout import (
    Anchors,
    Climbs,
    Features,
    Forest,
    PlayableBounds,
    QuarryLayout,
    Roads,
    Surfaces,
    Terrace,
)


@pytest.fixture
def build_layout(
    quarry_layout: QuarryLayout,
    terrace: Terrace,
    roads: Roads,
    features: Features,
    climbs: Climbs,
    surfaces: Surfaces,
    forest: Forest,
    anchors: Anchors,
    playable_bounds: PlayableBounds,
) -> QuarryLayout:
    return dataclasses.replace(
        quarry_layout,
        terrace=terrace,
        roads=roads,
        features=features,
        climbs=climbs,
        surfaces=surfaces,
        forest=forest,
        anchors=anchors,
        playable_bounds=playable_bounds,
    )
