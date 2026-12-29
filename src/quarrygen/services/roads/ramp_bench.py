from dataclasses import dataclass

import numpy as np

from quarrygen.constants import ROAD_BENCH_SUFFIX
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import RampBench
from quarrygen.services.roads.ramp_builder import RampRoads, RampSpec
from quarrygen.services.roads.road import Road, SetHeights


@dataclass(frozen=True, eq=False)
class Bench:
    road: Road
    face: int
    clockwise: bool


class BenchBuilder:
    def __init__(self, settings: RampBench) -> None:
        self._settings = settings

    def build(self, spec: RampSpec, roads: RampRoads) -> Bench:
        chain = tuple(road for road in (roads.top_link, roads.ramp, roads.foot_link) if road is not None)
        centreline = self._joined(tuple(road.centreline for road in chain))
        heights = self._joined(tuple(road.heights() for road in chain))
        shift = (self._settings.wall_verge - self._settings.edge_verge) / 2.0
        return Bench(
            Road(
                spec.name + ROAD_BENCH_SUFFIX,
                spec.surface,
                centreline + shift * self._towards_wall(centreline, spec.ramp.clockwise),
                spec.ramp.width + self._settings.wall_verge + self._settings.edge_verge,
                SetHeights(heights),
                self._settings.fill_slope,
            ),
            spec.face,
            spec.ramp.clockwise,
        )

    @staticmethod
    def _joined(parts: tuple[FloatArray, ...]) -> FloatArray:
        return np.concatenate([parts[0], *(part[1:] for part in parts[1:])])

    @staticmethod
    def _towards_wall(centreline: FloatArray, clockwise: bool) -> FloatArray:
        along = np.gradient(centreline, axis=0)
        left = np.stack([-along[:, 1], along[:, 0]], axis=-1) / np.linalg.norm(along, axis=1, keepdims=True)
        return np.asarray(left if clockwise else -left, dtype=np.float64)
