from typing import Any

from quarrygen.constants import (
    LAYOUT_AMPLITUDE_KEY,
    LAYOUT_DISTANCE_NOISE_KEY,
    LAYOUT_FACE_NOISE_KEY,
    LAYOUT_SEED_KEY,
    LAYOUT_WAVELENGTH_KEY,
    NOISE_MAX_SEED,
)
from quarrygen.services.layout.layout_fields import LayoutFields
from quarrygen.services.layout.quarry_layout import EdgeNoise, NoiseLayer


class EdgeNoiseReader:
    def read(self, fields: LayoutFields) -> EdgeNoise:
        return EdgeNoise(
            self._layer(fields.section(LAYOUT_DISTANCE_NOISE_KEY)),
            self._layer(fields.section(LAYOUT_FACE_NOISE_KEY)),
        )

    @staticmethod
    def _layer(fields: LayoutFields) -> NoiseLayer:
        return NoiseLayer(
            fields.bounded_integer(LAYOUT_SEED_KEY, 0, NOISE_MAX_SEED),
            fields.non_negative_number(LAYOUT_AMPLITUDE_KEY),
            fields.positive_number(LAYOUT_WAVELENGTH_KEY),
        )


class EdgeNoiseWriter:
    def write(self, edge_noise: EdgeNoise) -> dict[str, Any]:
        return {
            LAYOUT_DISTANCE_NOISE_KEY: self._layer(edge_noise.distance),
            LAYOUT_FACE_NOISE_KEY: self._layer(edge_noise.face),
        }

    @staticmethod
    def _layer(layer: NoiseLayer) -> dict[str, Any]:
        return {
            LAYOUT_SEED_KEY: layer.seed,
            LAYOUT_AMPLITUDE_KEY: layer.amplitude,
            LAYOUT_WAVELENGTH_KEY: layer.wavelength,
        }
