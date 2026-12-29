import math
from dataclasses import dataclass

import numpy as np

from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff


def curve_tangent(radius: float, grade: float) -> float:
    return radius * math.tan(math.atan(grade) / 2.0)


@dataclass(frozen=True)
class LaneSection:
    run_out_start: float
    top: float
    foot: float
    top_height: float
    bottom_height: float
    grade: float
    foot_radius: float = 0.0
    crest_radius: float = 0.0
    name: str = "slope"

    def __post_init__(self) -> None:
        if not math.isfinite(self.top_height - self.bottom_height) or not self.crest_end() <= self.foot_start():
            raise ValueError(
                f"{self.name}: a slope of {self.top_height - self.bottom_height:.1f} m at grade {self.grade} is too "
                f"short for a crest radius of {self.crest_radius} m and a foot radius of {self.foot_radius} m"
            )

    def crest_start(self) -> float:
        return self.top - curve_tangent(self.crest_radius, self.grade)

    def crest_end(self) -> float:
        return self.top + curve_tangent(self.crest_radius, self.grade) * math.cos(math.atan(self.grade))

    def foot_start(self) -> float:
        return self.foot - curve_tangent(self.foot_radius, self.grade) * math.cos(math.atan(self.grade))

    def foot_end(self) -> float:
        return self.foot + curve_tangent(self.foot_radius, self.grade)

    def heights(self, stations: FloatArray) -> FloatArray:
        straight = np.clip(
            self.bottom_height + self.grade * (self.foot - stations), self.bottom_height, self.top_height
        )
        crest = self.top_height - self._sagitta(self.crest_radius, stations - self.crest_start())
        foot = self.bottom_height + self._sagitta(self.foot_radius, self.foot_end() - stations)
        crested = np.where(self._on_crest(stations), crest, straight)
        return np.asarray(np.where(self._on_foot(stations), foot, crested), dtype=np.float64)

    def on_curve(self, stations: FloatArray) -> BoolArray:
        return self._on_crest(stations) | self._on_foot(stations)

    def along_weights(self, stations: FloatArray, blend: float) -> FloatArray:
        return cosine_falloff(self.outside(stations) / blend)

    def outside(self, stations: FloatArray) -> FloatArray:
        return np.asarray(
            np.maximum(np.maximum(self.run_out_start - stations, stations - self.foot_end()), 0.0), dtype=np.float64
        )

    def levels(self) -> FloatArray:
        return np.array([self.top_height, self.bottom_height], dtype=np.float64)

    def spreads(
        self, stations: FloatArray, laterals: FloatArray, bank_slope: float, crest_slope: float, foot_slope: float
    ) -> FloatArray:
        along = crest_slope * np.maximum(self.crest_start() - stations, 0.0) + foot_slope * np.maximum(
            stations - self.foot_end(), 0.0
        )
        return np.asarray(np.hypot(bank_slope * laterals, along), dtype=np.float64)

    def slope_distances(self, stations: FloatArray) -> FloatArray:
        return np.asarray(
            np.maximum(np.maximum(self.crest_start() - stations, stations - self.foot_end()), 0.0), dtype=np.float64
        )

    def _on_crest(self, stations: FloatArray) -> BoolArray:
        return np.asarray((stations > self.crest_start()) & (stations < self.crest_end()), dtype=np.bool_)

    def _on_foot(self, stations: FloatArray) -> BoolArray:
        return np.asarray((stations > self.foot_start()) & (stations < self.foot_end()), dtype=np.bool_)

    @staticmethod
    def _sagitta(radius: float, run: FloatArray) -> FloatArray:
        return np.asarray(radius - np.sqrt(np.maximum(radius**2 - np.square(run), 0.0)), dtype=np.float64)
