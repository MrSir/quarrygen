import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from quarrygen.constants import (
    RELIEF_DEPTH_DECIMALS,
    RELIEF_DEPTHS_KEY,
    RELIEF_MAP_FORMAT_VERSION,
    RELIEF_SPACING_KEY,
    RELIEF_VERSION_KEY,
)
from quarrygen.services.geometry.arrays import FloatArray


class ReliefMapError(ValueError):
    pass


@dataclass(frozen=True, eq=False)
class ReliefMap:
    spacing: float
    depths: FloatArray

    def __post_init__(self) -> None:
        if not (np.isfinite(self.spacing) and self.spacing > 0.0):
            raise ReliefMapError(f"relief map spacing must be a positive number, is {self.spacing}")
        if self.depths.ndim != 2 or min(self.depths.shape) < 2:
            raise ReliefMapError("relief map needs at least 2 x 2 depths")
        if not np.all(np.isfinite(self.depths)):
            raise ReliefMapError("relief map holds a NaN or infinite depth")

    @property
    def width(self) -> float:
        return (self.depths.shape[1] - 1) * self.spacing

    @property
    def height(self) -> float:
        return (self.depths.shape[0] - 1) * self.spacing


def save_relief_map(relief: ReliefMap, path: Path) -> None:
    rows = ",\n".join(json.dumps(row) for row in np.round(relief.depths, RELIEF_DEPTH_DECIMALS).tolist())
    path.write_text(
        f'{{"{RELIEF_VERSION_KEY}": {RELIEF_MAP_FORMAT_VERSION}, "{RELIEF_SPACING_KEY}": {relief.spacing}, '
        f'"{RELIEF_DEPTHS_KEY}": [\n{rows}\n]}}\n',
        encoding="utf-8",
    )


def load_relief_map(path: Path) -> ReliefMap:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        version = document[RELIEF_VERSION_KEY]
        spacing = float(document[RELIEF_SPACING_KEY])
        depths = np.array(document[RELIEF_DEPTHS_KEY], dtype=np.float64)
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise ReliefMapError(f"{path} is not a relief map: {error}") from error
    if version != RELIEF_MAP_FORMAT_VERSION:
        raise ReliefMapError(f"{path} has format version {version}, not {RELIEF_MAP_FORMAT_VERSION}")
    return ReliefMap(spacing, depths)
