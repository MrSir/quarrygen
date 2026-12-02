import numpy as np
import pytest

from quarrygen.services.geometry.segments import project_onto_segments


@pytest.mark.parametrize(
    ("point", "squared_distance", "fraction"),
    [
        ((2.0, 3.0), 9.0, 0.5),
        ((-3.0, 4.0), 25.0, 0.0),
        ((7.0, -1.0), 10.0, 1.0),
        ((0.0, 0.0), 0.0, 0.0),
    ],
)
def test_project_onto_segments_one_segment(
    point: tuple[float, float], squared_distance: float, fraction: float
) -> None:
    projection = project_onto_segments(np.array([point]), np.array([[0.0, 0.0]]), np.array([[4.0, 0.0]]))

    np.testing.assert_allclose(
        [[[squared_distance]], [[fraction]]], [projection.squared_distances, projection.fractions]
    )


def test_project_onto_segments_gives_one_value_per_point_and_segment() -> None:
    points = np.array([[0.0, 1.0], [5.0, 5.0], [1.0, 0.0]])
    starts = np.array([[0.0, 0.0], [0.0, 0.0]])
    edges = np.array([[2.0, 0.0], [0.0, 2.0]])

    projection = project_onto_segments(points, starts, edges)

    np.testing.assert_allclose([[1.0, 0.0], [34.0, 34.0], [0.0, 1.0]], projection.squared_distances)
    np.testing.assert_allclose([[0.0, 0.5], [1.0, 1.0], [0.5, 0.0]], projection.fractions)


def test_project_onto_segments_measures_a_zero_length_segment_from_its_start() -> None:
    projection = project_onto_segments(np.array([[3.0, 4.0]]), np.array([[0.0, 0.0]]), np.zeros((1, 2)))

    np.testing.assert_allclose([[[25.0]], [[0.0]]], [projection.squared_distances, projection.fractions])
