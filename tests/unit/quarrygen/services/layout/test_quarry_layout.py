import pytest

from quarrygen.services.layout.quarry_layout import EdgeNoise, Hillside, MapSize, NoiseLayer, Point2, QuarryLayout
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


def test_hillside_flat_is_level() -> None:
    assert Hillside(0.0, (0.0, 1.0)) == Hillside.flat()


def test_noise_layer_silent_has_no_amplitude() -> None:
    assert NoiseLayer(0, 0.0, 1.0) == NoiseLayer.silent()


def test_edge_noise_silent_has_two_silent_layers() -> None:
    assert EdgeNoise(NoiseLayer.silent(), NoiseLayer.silent()) == EdgeNoise.silent()


def test_quarry_layout_sections_default_to_none() -> None:
    layout = QuarryLayout(MapSize(*UNIT_SQUARE_MAP_SIZE), ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)))

    assert (None, None, None, None) == (layout.terrace, layout.hillside, layout.edge_noise, layout.roads)
