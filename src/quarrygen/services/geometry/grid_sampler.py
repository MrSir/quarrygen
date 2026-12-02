import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING
from quarrygen.services.geometry.arrays import FloatArray


class GridSampler:
    def __init__(self, heights: FloatArray, spacing: float = HEIGHT_GRID_SPACING) -> None:
        self._heights = heights
        self._spacing = spacing

    def sample(self, points: FloatArray) -> FloatArray:
        rows, columns = self._heights.shape
        x = np.clip(points[..., 0] / self._spacing, 0.0, columns - 1.0)
        y = np.clip(points[..., 1] / self._spacing, 0.0, rows - 1.0)
        left = np.minimum(np.floor(x).astype(int), max(columns - 2, 0))
        bottom = np.minimum(np.floor(y).astype(int), max(rows - 2, 0))
        right = np.minimum(left + 1, columns - 1)
        top = np.minimum(bottom + 1, rows - 1)
        across = x - left
        up = y - bottom
        lower = self._heights[bottom, left] * (1.0 - across) + self._heights[bottom, right] * across
        upper = self._heights[top, left] * (1.0 - across) + self._heights[top, right] * across
        return np.asarray(lower * (1.0 - up) + upper * up, dtype=np.float64)
