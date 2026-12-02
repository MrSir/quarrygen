from dataclasses import dataclass

import numpy as np

from quarrygen.constants import GEOMETRY_EPSILON
from quarrygen.services.geometry.arrays import FloatArray


@dataclass(frozen=True)
class SegmentProjection:
    squared_distances: FloatArray
    fractions: FloatArray


def project_onto_segments(points: FloatArray, starts: FloatArray, edges: FloatArray) -> SegmentProjection:
    offsets = points[:, np.newaxis, :] - starts[np.newaxis, :, :]
    lengths_squared = np.maximum(np.einsum("sk,sk->s", edges, edges), GEOMETRY_EPSILON)
    fractions = np.clip(np.einsum("psk,sk->ps", offsets, edges) / lengths_squared, 0.0, 1.0)
    closest = offsets - fractions[:, :, np.newaxis] * edges[np.newaxis, :, :]
    return SegmentProjection(np.einsum("psk,psk->ps", closest, closest), fractions)
