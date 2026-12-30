from collections.abc import Iterator
from contextlib import contextmanager

import numpy as np
import pytest

from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.outline.signed_distance import SignedDistanceField


@contextmanager
def recorded_outline_distances(point_counts: list[int]) -> Iterator[None]:
    evaluate = SignedDistanceField.evaluate

    def spy(field: SignedDistanceField, points: FloatArray) -> FloatArray:
        point_counts.append(int(np.prod(np.shape(points)[:-1])))
        return evaluate(field, points)

    with pytest.MonkeyPatch.context() as patcher:
        patcher.setattr(SignedDistanceField, "evaluate", spy)
        yield
