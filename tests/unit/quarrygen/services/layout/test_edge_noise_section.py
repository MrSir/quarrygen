from typing import Any

import pytest

from quarrygen.constants import NOISE_MAX_SEED
from quarrygen.services.layout.edge_noise_section import EdgeNoiseReader, EdgeNoiseWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import EdgeNoise

EDGE_NOISE_PATH = "layout.edge_noise"


def read(data: dict[str, Any]) -> EdgeNoise:
    return EdgeNoiseReader().read(LayoutFields(data, EDGE_NOISE_PATH))


def test_read(edge_noise_data: dict[str, Any], edge_noise: EdgeNoise) -> None:
    assert edge_noise == read(edge_noise_data)


@pytest.mark.parametrize("layer", ["distance", "face"])
@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("seed", -1, f"seed: must be between 0 and {NOISE_MAX_SEED}, is -1"),
        ("seed", NOISE_MAX_SEED + 1, f"seed: must be between 0 and {NOISE_MAX_SEED}, is {NOISE_MAX_SEED + 1}"),
        ("seed", 1.5, "seed: must be a whole number"),
        ("seed", True, "seed: must be a whole number"),
        ("amplitude", -0.5, "amplitude: must be at least 0, is -0.5"),
        ("wavelength", 0.0, "wavelength: must be greater than 0, is 0.0"),
    ],
)
def test_read_rejects_bad_values(
    layer: str,
    key: str,
    value: Any,
    message: str,
    edge_noise_data: dict[str, Any],
) -> None:
    edge_noise_data[layer][key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(edge_noise_data)

    assert f"{EDGE_NOISE_PATH}.{layer}.{message}" == str(error_info.value)


@pytest.mark.parametrize("layer", ["distance", "face"])
def test_read_rejects_a_missing_layer(layer: str, edge_noise_data: dict[str, Any]) -> None:
    del edge_noise_data[layer]

    with pytest.raises(LayoutFormatError) as error_info:
        read(edge_noise_data)

    assert f"{EDGE_NOISE_PATH}.{layer}: missing" == str(error_info.value)


@pytest.mark.parametrize(("key", "value"), [("seed", 0), ("seed", NOISE_MAX_SEED), ("amplitude", 0.0)])
def test_read_accepts_values_at_the_limits(key: str, value: float, edge_noise_data: dict[str, Any]) -> None:
    edge_noise_data["face"][key] = value

    assert value == getattr(read(edge_noise_data).face, key)


def test_write(edge_noise_data: dict[str, Any], edge_noise: EdgeNoise) -> None:
    assert edge_noise_data == EdgeNoiseWriter().write(edge_noise)


def test_write_then_read_round_trips(edge_noise: EdgeNoise) -> None:
    assert edge_noise == read(EdgeNoiseWriter().write(edge_noise))
