from pathlib import Path

import numpy as np
import pytest

from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import quarry_heights
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.layout.quarry_layout import Features, QuarryLayout
from quarrygen.services.profile.pit_height_field import PitHeightField, pit_height_field
from tests.carved_ground import CarvedGround, carved_ground
from tests.constants.features import FEATURE_AREA_NAMES


@pytest.fixture(scope="session")
def features_layout(features_layout_path: Path) -> QuarryLayout:
    return load_layout(features_layout_path)


@pytest.fixture(scope="session")
def layout_features(features_layout: QuarryLayout) -> Features:
    assert features_layout.features is not None
    return features_layout.features


@pytest.fixture(scope="session")
def features_terrain(features_layout: QuarryLayout) -> PitHeightField:
    return pit_height_field(features_layout)


@pytest.fixture(scope="session")
def features_ground(features_layout: QuarryLayout) -> CarvedGround:
    return carved_ground(features_layout)


@pytest.fixture(scope="session")
def carved(features_ground: CarvedGround) -> FloatArray:
    return features_ground.heights


@pytest.fixture(scope="session")
def featured(features_layout: QuarryLayout) -> FeatureResult:
    return quarry_heights(features_layout)


@pytest.fixture(scope="session")
def change(featured: FeatureResult, carved: FloatArray) -> FloatArray:
    return np.asarray(featured.heights - carved, dtype=np.float64)


@pytest.fixture(scope="session")
def area_masks(featured: FeatureResult) -> dict[str, BoolArray]:
    return {area.name: area.mask for area in featured.areas}


@pytest.fixture(scope="session")
def road_masks(area_masks: dict[str, BoolArray]) -> dict[str, BoolArray]:
    return {name: mask for name, mask in area_masks.items() if name not in FEATURE_AREA_NAMES}


@pytest.fixture(scope="session")
def road_mask(road_masks: dict[str, BoolArray], carved: FloatArray) -> BoolArray:
    mask = np.zeros(carved.shape, dtype=np.bool_)
    for footprint in road_masks.values():
        mask |= footprint
    return mask


@pytest.fixture(scope="session")
def terrace_coordinates(features_ground: CarvedGround) -> FloatArray:
    return features_ground.terrace_coordinates
