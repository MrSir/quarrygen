import json
from pathlib import Path

import numpy as np

from quarrygen.constants import (
    GEOMETRY_EPSILON,
    RELIEF_COVERAGE,
    RELIEF_LIMIT,
    RELIEF_MARGIN,
    RELIEF_MESH_TRIANGLES_KEY,
    RELIEF_MESH_VERTICES_KEY,
    RELIEF_TREND_WINDOW,
)
from quarrygen.services.geometry.arrays import BoolArray, FloatArray, Int64Array
from quarrygen.services.geometry.polyline import MovingAverage
from quarrygen.services.walls.relief_map import ReliefMap, ReliefMapError


class ReliefProjector:
    def __init__(self, spacing: float) -> None:
        if not (np.isfinite(spacing) and spacing > 0.0):
            raise ReliefMapError(f"relief map spacing must be a positive number, is {spacing}")
        self._spacing = spacing

    def project(self, vertices: FloatArray, triangles: Int64Array) -> ReliefMap:
        front = self.front(vertices, triangles)
        across = np.array([-front[1], front[0]])
        flat = np.column_stack([vertices[:, :2] @ across, vertices[:, 2], vertices[:, :2] @ front])
        flat -= flat.min(axis=0)
        depths = self.nearest_depths(flat, triangles)
        return ReliefMap(self._spacing, self.detrended(self.filled(self.cropped(depths))))

    @staticmethod
    def front(vertices: FloatArray, triangles: Int64Array) -> FloatArray:
        corners = vertices[triangles]
        areas = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]).sum(axis=0)[:2]
        length = float(np.linalg.norm(areas))
        if length <= GEOMETRY_EPSILON:
            raise ReliefMapError("the mesh faces no horizontal direction, so it has no front to project")
        return np.asarray(areas / length, dtype=np.float64)

    def nearest_depths(self, flat: FloatArray, triangles: Int64Array) -> FloatArray:
        columns, rows = (np.floor(flat[:, :2].max(axis=0) / self._spacing).astype(int) + 1).tolist()
        depths = np.full((rows, columns), -np.inf)
        for corners in flat[triangles]:
            self._draw(depths, corners)
        return depths

    def _draw(self, depths: FloatArray, corners: FloatArray) -> None:
        planar = corners[:, :2] / self._spacing
        first, second = planar[1] - planar[0], planar[2] - planar[0]
        area = first[0] * second[1] - first[1] * second[0]
        if abs(area) <= GEOMETRY_EPSILON:
            return
        low = np.ceil(planar.min(axis=0)).astype(int)
        high = np.floor(planar.max(axis=0)).astype(int) + 1
        x, y = np.meshgrid(np.arange(low[0], high[0]) - planar[0, 0], np.arange(low[1], high[1]) - planar[0, 1])
        across = (x * second[1] - y * second[0]) / area
        up = (first[0] * y - first[1] * x) / area
        inside = (across >= 0.0) & (up >= 0.0) & (across + up <= 1.0)
        depth = corners[0, 2] + across * (corners[1, 2] - corners[0, 2]) + up * (corners[2, 2] - corners[0, 2])
        window = depths[low[1] : high[1], low[0] : high[0]]
        window[inside] = np.maximum(window[inside], depth[inside])

    @staticmethod
    def cropped(depths: FloatArray) -> FloatArray:
        covered = np.isfinite(depths)
        kept = depths
        while min(kept.shape) >= 2:
            shares = [covered[0].mean(), covered[-1].mean(), covered[:, 0].mean(), covered[:, -1].mean()]
            worst = int(np.argmin(shares))
            if shares[worst] >= RELIEF_COVERAGE:
                return kept
            trim = ((slice(1, None),), (slice(-1),), (slice(None), slice(1, None)), (slice(None), slice(-1)))[worst]
            kept, covered = kept[trim], covered[trim]
        raise ReliefMapError("the mesh covers no rectangle that can become a relief map")

    @staticmethod
    def filled(depths: FloatArray) -> FloatArray:
        filled = np.array(depths)
        while not np.all(known := np.isfinite(filled)):
            total, count = ReliefProjector._neighbours(np.where(known, filled, 0.0), known)
            reached = ~known & (count > 0)
            filled[reached] = total[reached] / count[reached]
        return filled

    @staticmethod
    def _neighbours(values: FloatArray, known: BoolArray) -> tuple[FloatArray, FloatArray]:
        padded, marks = np.pad(values, 1), np.pad(known.astype(np.float64), 1)
        sides = ((slice(None, -2), slice(1, -1)), (slice(2, None), slice(1, -1)))
        steps = (*sides, *((columns, rows) for rows, columns in sides))
        return (
            np.asarray(sum(padded[step] for step in steps), dtype=np.float64),
            np.asarray(sum(marks[step] for step in steps), dtype=np.float64),
        )

    def detrended(self, depths: FloatArray) -> FloatArray:
        average = MovingAverage(round(RELIEF_TREND_WINDOW / self._spacing))
        trend = average.open(average.open(depths).T).T
        margin = min(round(RELIEF_MARGIN / self._spacing), (min(depths.shape) - 2) // 2)
        kept = slice(margin, -margin or None)
        return np.asarray(np.clip(depths - trend, -RELIEF_LIMIT, RELIEF_LIMIT)[kept, kept], dtype=np.float64)


def project_mesh_file(path: Path, spacing: float) -> ReliefMap:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        vertices = np.array(document[RELIEF_MESH_VERTICES_KEY], dtype=np.float64).reshape(-1, 3)
        triangles = np.array(document[RELIEF_MESH_TRIANGLES_KEY], dtype=np.int64).reshape(-1, 3)
    except (KeyError, TypeError, ValueError) as error:
        raise ReliefMapError(f"{path} is not a mesh file: {error}") from error
    if not len(triangles) or not np.all(np.isfinite(vertices)):
        raise ReliefMapError(f"{path} has no triangles, or a NaN or infinite vertex")
    if np.min(triangles) < 0 or np.max(triangles) >= len(vertices):
        raise ReliefMapError(f"{path} has a triangle with an unknown vertex")
    return ReliefProjector(spacing).project(vertices, triangles)
