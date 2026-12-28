import numpy as np

from quarrygen.constants import BLASTED_STYLE, WALL_ACCENT_STYLES
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import WallZone


class WallStyles:
    def __init__(
        self, zones: tuple[WallZone, ...], face: int, blend: float, line: FaceLine, pit_centre: FloatArray
    ) -> None:
        self._loop = line.length()
        self._blend = blend
        self._zones = tuple(
            (WALL_ACCENT_STYLES.index(zone.style), self._station(line, pit_centre, zone.angle_degrees), zone.length)
            for zone in zones
            if zone.face == face
        )

    def weights(self, stations: FloatArray) -> FloatArray:
        weights = np.zeros((*stations.shape, len(WALL_ACCENT_STYLES)))
        for style, centre, length in self._zones:
            offset = np.abs((stations - centre + self._loop / 2.0) % self._loop - self._loop / 2.0)
            inside = np.clip((length / 2.0 - offset) / self._blend + 0.5, 0.0, 1.0)
            weights[..., style] = np.maximum(weights[..., style], inside)
        return np.asarray(weights / np.maximum(np.sum(weights, axis=-1, keepdims=True), 1.0), dtype=np.float64)

    @staticmethod
    def names(weights: FloatArray) -> tuple[str, ...]:
        used = tuple(name for index, name in enumerate(WALL_ACCENT_STYLES) if np.any(weights[..., index] > 0.0))
        return used if np.all(np.sum(weights, axis=-1) >= 1.0) else (BLASTED_STYLE, *used)

    @staticmethod
    def _station(line: FaceLine, pit_centre: FloatArray, angle_degrees: float) -> float:
        offsets = line.toe - pit_centre
        turned = np.degrees(np.arctan2(offsets[:, 1], offsets[:, 0])) - angle_degrees
        return float(line.stations()[int(np.argmin(np.abs((turned + 180.0) % 360.0 - 180.0)))])
