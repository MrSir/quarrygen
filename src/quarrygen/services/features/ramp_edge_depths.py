import numpy as np

from quarrygen.constants import CUT_EDGE_STEP, LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.faces.ramp_face_lines import CutLip
from quarrygen.services.features.safety_berm import EdgeDepthSource
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.falloff import cosine_falloff
from quarrygen.services.geometry.polyline import cumulative_lengths, points_at
from quarrygen.services.geometry.polyline_distance import PolylineDistance
from quarrygen.services.profile.terrace_profile import EdgeDepths
from quarrygen.services.roads.road_carver import GridWindows


class CutEdge:
    def __init__(self, lip: CutLip) -> None:
        self.face = lip.face
        self.setback = lip.setback
        self._lip = lip.points
        self._length = float(cumulative_lengths(lip.points)[-1])
        self._pit_side = -1.0 if lip.clockwise else 1.0

    def start(self) -> FloatArray:
        return np.asarray(self._lip[0], dtype=np.float64)

    def deepen(self, points: FloatArray, depths: FloatArray, reach: float) -> FloatArray:
        projection = PolylineDistance(self._lip).project(points, reach)
        stations = projection.stations.ravel()
        near = (projection.distances <= reach) & (projection.stations > 0.0) & (projection.stations < self._length)
        nearest = points_at(self._lip, stations).reshape(points.shape)
        ahead = points_at(self._lip, np.minimum(stations + CUT_EDGE_STEP, self._length)).reshape(points.shape)
        behind = points_at(self._lip, np.maximum(stations - CUT_EDGE_STEP, 0.0)).reshape(points.shape)
        along, across = ahead - behind, points - nearest
        left = along[..., 0] * across[..., 1] - along[..., 1] * across[..., 0]
        signed = np.where(near, projection.distances, 0.0) * np.sign(left) * self._pit_side
        return np.asarray(np.where(near, np.maximum(depths, signed), depths), dtype=np.float64)


class CutStartGaps:
    def __init__(self, cuts: tuple[CutEdge, ...], clear: float, taper: float, windows: GridWindows) -> None:
        self._cuts = cuts
        self._clear = clear
        self._taper = taper
        self._windows = windows

    def factor(self, shape: tuple[int, ...]) -> FloatArray:
        factor = np.ones(shape)
        for cut in self._cuts:
            window = self._windows.around(cut.start()[np.newaxis, :], self._clear + self._taper)
            distances = np.linalg.norm(window.points - cut.start(), axis=-1)
            faded = 1.0 - cosine_falloff(np.maximum(distances - self._clear, 0.0) / self._taper)
            factor[window.rows, window.columns] = np.minimum(factor[window.rows, window.columns], faded)
        return factor


class RampEdgeDepths:
    def __init__(self, terrain: EdgeDepthSource, cuts: tuple[CutEdge, ...], reach: float) -> None:
        self._terrain = terrain
        self._cuts = cuts
        self._reach = reach

    def outline_distances(self, points: FloatArray) -> FloatArray:
        return self._terrain.outline_distances(points)

    def evaluate(self, points: FloatArray, outline_distances: FloatArray | None = None) -> FloatArray:
        return self._terrain.evaluate(points, outline_distances)

    def edge_depths(self, points: FloatArray, outline_distances: FloatArray | None = None) -> EdgeDepths:
        bare = self._terrain.edge_depths(points, outline_distances)
        depths = [bare.face(face) for face in (UPPER_FACE_INDEX, LOWER_FACE_INDEX)]
        for cut in self._cuts:
            depths[cut.face] = cut.deepen(points, depths[cut.face], self._reach)
        return EdgeDepths(*depths)
