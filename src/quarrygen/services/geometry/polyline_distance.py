from dataclasses import dataclass

import numpy as np

from quarrygen.constants import POINT_DIMENSIONS, SIGNED_DISTANCE_TILE_SIZE
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.polyline import cumulative_lengths
from quarrygen.services.geometry.segments import project_onto_segments
from quarrygen.services.geometry.tiles import tile_members


@dataclass(frozen=True)
class PolylineProjection:
    distances: FloatArray
    stations: FloatArray


class PolylineDistance:
    def __init__(self, polyline: FloatArray, tile_size: float = SIGNED_DISTANCE_TILE_SIZE) -> None:
        vertices = np.asarray(polyline, dtype=np.float64)
        self._starts = vertices[:-1]
        self._edges = vertices[1:] - vertices[:-1]
        self._segment_stations = cumulative_lengths(vertices)[:-1]
        self._segment_lengths = np.linalg.norm(self._edges, axis=1)
        self._tile_size = tile_size
        self._tile_radius = tile_size * np.sqrt(2.0) / 2.0

    def project(self, points: FloatArray, reach: float) -> PolylineProjection:
        coordinates = np.asarray(points, dtype=np.float64)
        flat = coordinates.reshape(-1, POINT_DIMENSIONS)
        distances = np.full(len(flat), np.inf)
        stations = np.zeros(len(flat))
        tile_keys = np.floor(flat / self._tile_size)
        for members in tile_members(tile_keys):
            candidates = self._candidates(tile_keys[members[0]], reach)
            if not candidates.any():
                continue
            distances[members], stations[members] = self._nearest(flat[members], candidates)
        return PolylineProjection(distances.reshape(coordinates.shape[:-1]), stations.reshape(coordinates.shape[:-1]))

    def _candidates(self, tile_key: FloatArray, reach: float) -> FloatArray:
        centre = ((tile_key + 0.5) * self._tile_size)[np.newaxis, :]
        squared = project_onto_segments(centre, self._starts, self._edges).squared_distances[0]
        return np.asarray(np.sqrt(squared) <= reach + self._tile_radius)

    def _nearest(self, points: FloatArray, candidates: FloatArray) -> tuple[FloatArray, FloatArray]:
        projection = project_onto_segments(points, self._starts[candidates], self._edges[candidates])
        nearest = np.argmin(projection.squared_distances, axis=1)
        rows = np.arange(len(points))
        stations = (
            self._segment_stations[candidates][nearest]
            + projection.fractions[rows, nearest] * self._segment_lengths[candidates][nearest]
        )
        return np.sqrt(projection.squared_distances[rows, nearest]), stations
