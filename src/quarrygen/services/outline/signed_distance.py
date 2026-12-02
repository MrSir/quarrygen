import numpy as np

from quarrygen.constants import POINT_DIMENSIONS, SIGNED_DISTANCE_TILE_SIZE
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.segments import project_onto_segments
from quarrygen.services.geometry.tiles import tile_members


class SignedDistanceField:
    def __init__(self, polyline: FloatArray, tile_size: float = SIGNED_DISTANCE_TILE_SIZE) -> None:
        vertices = np.asarray(polyline, dtype=np.float64)
        self._starts = vertices[:-1]
        self._edges = vertices[1:] - vertices[:-1]
        self._crossing_slopes = np.divide(
            self._edges[:, 0],
            self._edges[:, 1],
            out=np.zeros(len(self._edges)),
            where=self._edges[:, 1] != 0.0,
        )
        self._tile_size = tile_size
        self._tile_radius = tile_size * np.sqrt(2.0) / 2.0

    def evaluate(self, points: FloatArray) -> FloatArray:
        coordinates = np.asarray(points, dtype=np.float64)
        flat = coordinates.reshape(-1, POINT_DIMENSIONS)
        signed = np.empty(len(flat))
        tile_keys = np.floor(flat / self._tile_size)
        for members in tile_members(tile_keys):
            signed[members] = self._tile_signed_distances(flat[members], tile_keys[members[0]])
        return signed.reshape(coordinates.shape[:-1])

    def _tile_signed_distances(self, points: FloatArray, tile_key: FloatArray) -> FloatArray:
        centre = ((tile_key + 0.5) * self._tile_size)[np.newaxis, :]
        centre_distances = np.sqrt(self._squared_distances(centre, self._starts, self._edges)[0])
        nearest = float(centre_distances.min())
        candidates = centre_distances <= nearest + 2.0 * self._tile_radius
        squared = self._squared_distances(points, self._starts[candidates], self._edges[candidates])
        distances = np.sqrt(squared.min(axis=1))
        return np.where(self._tile_inside(points, centre, nearest), -distances, distances)

    def _tile_inside(self, points: FloatArray, centre: FloatArray, centre_distance: float) -> BoolArray:
        if centre_distance > self._tile_radius:
            return np.full(len(points), self._inside(centre)[0])
        return self._inside(points)

    @staticmethod
    def _squared_distances(points: FloatArray, starts: FloatArray, edges: FloatArray) -> FloatArray:
        return project_onto_segments(points, starts, edges).squared_distances

    def _inside(self, points: FloatArray) -> BoolArray:
        ys = points[:, 1:2]
        start_ys = self._starts[:, 1]
        straddles = (start_ys > ys) != (start_ys + self._edges[:, 1] > ys)
        crossing_xs = self._starts[:, 0] + (ys - start_ys) * self._crossing_slopes
        return np.count_nonzero(straddles & (points[:, 0:1] < crossing_xs), axis=1) % 2 == 1


def signed_distance(points: FloatArray, polyline: FloatArray) -> FloatArray:
    return SignedDistanceField(polyline).evaluate(points)
