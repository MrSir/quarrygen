import numpy as np
import pytest

from quarrygen.services.geometry.relief import relief


@pytest.mark.parametrize(
    ("heights", "expected"),
    [
        (([3.0],), 0.0),
        (([1.0, 4.0, 2.0],), 3.0),
        (([15.0, 15.0], [25.0]), 10.0),
        (([25.0], [15.0, 15.0]), 10.0),
        (([-5.0, 0.0], [2.0], [1.0]), 7.0),
        (([[0.0, 1.0], [2.0, 1000.0]], [-0.001]), 1000.001),
    ],
)
def test_relief_is_the_highest_less_the_lowest_of_all_the_heights(heights: tuple[object, ...], expected: float) -> None:
    assert expected == pytest.approx(relief(*(np.array(values, dtype=np.float64) for values in heights)))
