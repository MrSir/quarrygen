import numpy as np

from quarrygen.services.geometry.arrays import FloatArray


def vertex_grid(width: float, depth: float, spacing: float) -> FloatArray:
    xs = np.linspace(0.0, width, round(width / spacing) + 1)
    ys = np.linspace(0.0, depth, round(depth / spacing) + 1)
    return np.stack(np.meshgrid(xs, ys), axis=-1)
