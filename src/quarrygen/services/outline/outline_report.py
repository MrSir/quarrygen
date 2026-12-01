import numpy as np

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import QuarryLayout


class OutlineReportFormatter:
    def format(self, layout: QuarryLayout, polyline: FloatArray) -> str:
        lower = polyline.min(axis=0)
        upper = polyline.max(axis=0)
        size = upper - lower
        return "\n".join(
            (
                f"map {layout.map_size.width:.1f} x {layout.map_size.depth:.1f} m",
                f"outline {len(layout.outline)} control points, {len(polyline) - 1} polyline segments",
                f"length {self._length(polyline):.1f} m, area {self._area(polyline):.0f} m2",
                f"bounding box {size[0]:.1f} x {size[1]:.1f} m, from ({lower[0]:.1f}, {lower[1]:.1f}) "
                f"to ({upper[0]:.1f}, {upper[1]:.1f})",
                f"edge margins west {lower[0]:.1f}, east {layout.map_size.width - upper[0]:.1f}, "
                f"south {lower[1]:.1f}, north {layout.map_size.depth - upper[1]:.1f} m",
            ),
        )

    @staticmethod
    def _length(polyline: FloatArray) -> float:
        return float(np.linalg.norm(np.diff(polyline, axis=0), axis=1).sum())

    @staticmethod
    def _area(polyline: FloatArray) -> float:
        xs = polyline[:, 0]
        ys = polyline[:, 1]
        return abs(float(np.dot(xs[:-1], ys[1:]) - np.dot(xs[1:], ys[:-1]))) / 2.0
