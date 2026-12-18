import math

import numpy as np

from quarrygen.constants import SPLINE_LENGTH_OVERSAMPLING
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.outline.open_catmull_rom_spline import OpenCatmullRomSpline
from quarrygen.services.roads.road_paths import RoadPaths


class CurvedPaths:
    def __init__(self, paths: RoadPaths, oversampling: int = SPLINE_LENGTH_OVERSAMPLING) -> None:
        self._paths = paths
        self._oversampling = oversampling

    def polyline(self, points: FloatArray) -> FloatArray:
        corners = self._without_repeats(np.asarray(points, dtype=np.float64))
        spline = OpenCatmullRomSpline(corners)
        segments = [self._segment(spline, segment) for segment in range(spline.segment_count)]
        return self._paths.polyline(np.vstack([*segments, corners[-1:]]))

    def _segment(self, spline: OpenCatmullRomSpline, segment: int) -> FloatArray:
        start, end = spline.control_points[segment : segment + 2]
        count = math.ceil(float(np.linalg.norm(end - start)) / self._paths.spacing) * self._oversampling
        return spline.evaluate(segment, np.linspace(0.0, 1.0, count, endpoint=False))

    @staticmethod
    def _without_repeats(points: FloatArray) -> FloatArray:
        kept = np.ones(len(points), dtype=np.bool_)
        kept[1:] = np.any(~np.isclose(np.diff(points, axis=0), 0.0), axis=1)
        return points[kept]
