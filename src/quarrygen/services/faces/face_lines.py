from dataclasses import dataclass

import numpy as np

from quarrygen.constants import NORMAL_LINE_REACH, TERRACE_FACE_COORDINATES
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline import cumulative_lengths
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch


@dataclass(frozen=True, eq=False)
class FaceLine:
    toe: FloatArray
    lip: FloatArray
    inward: FloatArray
    toe_heights: FloatArray
    lip_heights: FloatArray

    def stations(self) -> FloatArray:
        return cumulative_lengths(self.toe)

    def length(self) -> float:
        return float(self.stations()[-1])

    def at(self, values: FloatArray, station: float) -> FloatArray:
        stations = self.stations()
        wrapped = station % stations[-1]
        if values.ndim == 1:
            return np.asarray(np.interp(wrapped, stations, values), dtype=np.float64)
        return np.array([np.interp(wrapped, stations, values[:, axis]) for axis in range(values.shape[1])])


class FaceLineSurveyor:
    def __init__(
        self, terrain: PitHeightField, lines: NormalLines, search: NormalLineSearch, face_rounding: float
    ) -> None:
        self._terrain = terrain
        self._lines = lines
        self._search = search
        self._face_rounding = face_rounding

    def survey(self, face: int) -> FaceLine:
        indices = self._lines.ring()
        lip_coordinate, toe_coordinate = TERRACE_FACE_COORDINATES[face]
        lip_knots = self.offsets(lip_coordinate)
        toe_knots = self.offsets(toe_coordinate)
        toe_offsets = toe_knots - self._face_rounding
        toe = self._lines.points(indices, toe_offsets)
        return FaceLine(
            toe,
            self._lines.points(indices, lip_knots + self._face_rounding),
            self._lines.points(indices, toe_offsets + 1.0) - toe,
            self._terrain.evaluate(self._lines.points(indices, toe_knots)),
            self._terrain.evaluate(self._lines.points(indices, lip_knots)),
        )

    def offsets(self, coordinate: float) -> FloatArray:
        indices = self._lines.ring()
        return self._search.solve(
            lambda points: self._terrain.terrace_coordinate(points) - coordinate,
            indices,
            np.full(len(indices), -NORMAL_LINE_REACH),
            np.full(len(indices), NORMAL_LINE_REACH),
        )
