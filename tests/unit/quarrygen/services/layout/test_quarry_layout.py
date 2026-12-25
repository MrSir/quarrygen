import pytest

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.layout.quarry_layout import (
    EdgeNoise,
    Hillside,
    MapSize,
    NoiseLayer,
    Point2,
    QuarryLayout,
    SafetyBerm,
    SpoilHeap,
)
from tests.constants.features import FEATURE_PICK_UP_HEAP, FEATURE_SAFETY_BERM
from tests.constants.layout import UNIT_SQUARE_MAP_SIZE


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


def test_hillside_flat_is_level() -> None:
    assert Hillside(0.0, (0.0, 1.0)) == Hillside.flat()


def test_noise_layer_silent_has_no_amplitude() -> None:
    assert NoiseLayer(0, 0.0, 1.0) == NoiseLayer.silent()


def test_edge_noise_silent_has_two_silent_layers() -> None:
    assert EdgeNoise(NoiseLayer.silent(), NoiseLayer.silent()) == EdgeNoise.silent()


def test_quarry_layout_sections_default_to_none() -> None:
    layout = QuarryLayout(MapSize(*UNIT_SQUARE_MAP_SIZE), ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)))

    assert (None, None, None, None, None, None, None, None, None) == (
        layout.terrace,
        layout.hillside,
        layout.edge_noise,
        layout.roads,
        layout.features,
        layout.climbs,
        layout.surfaces,
        layout.forest,
        layout.anchors,
    )


@pytest.mark.parametrize(
    ("face", "expected"),
    [(UPPER_FACE_INDEX, FEATURE_SAFETY_BERM[3]), (LOWER_FACE_INDEX, FEATURE_SAFETY_BERM[4])],
)
def test_safety_berm_edge_offset_is_the_rim_offset_for_the_upper_face_and_the_lip_offset_for_the_lower(
    face: int, expected: float
) -> None:
    assert expected == SafetyBerm(*FEATURE_SAFETY_BERM).edge_offset(face)


def test_spoil_heap_long_side_defaults_to_none() -> None:
    assert SpoilHeap(*FEATURE_PICK_UP_HEAP).long_side is None
