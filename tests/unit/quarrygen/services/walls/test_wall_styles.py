import numpy as np
import pytest

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX, WALL_ACCENT_STYLES
from quarrygen.services.layout.quarry_layout import WallZone
from quarrygen.services.walls.wall_styles import WallStyles
from tests.constants.faces import FACE_CIRCLE_CENTRE
from tests.wall_support import wall_line

SAWN, WEATHERED = (WALL_ACCENT_STYLES.index(name) for name in ("sawn", "weathered"))
BLEND = 10.0
LENGTH = 40.0


def styles(*zones: WallZone, face: int = LOWER_FACE_INDEX, blend: float = BLEND) -> WallStyles:
    return WallStyles(zones, face, blend, wall_line(), np.asarray(FACE_CIRCLE_CENTRE))


def zone(style: str = "sawn", angle: float = 90.0, length: float = LENGTH) -> WallZone:
    return WallZone(style, LOWER_FACE_INDEX, angle, length)


@pytest.mark.parametrize("angle", [-270.0, 0.0, 90.0, 179.0, 450.0])
def test_weights_fade_evenly_over_the_blend_round_the_end_of_the_zone(angle: float) -> None:
    centre = wall_line().length() * (angle % 360.0) / 360.0
    offsets = np.array([0.0, 14.9, 20.0, 22.5, 25.1])

    for side in (-1.0, 1.0):
        weights = styles(zone(angle=angle)).weights(centre + side * offsets)

        np.testing.assert_allclose([1.0, 1.0, 0.5, 0.25, 0.0], weights[:, SAWN], atol=0.02)
        np.testing.assert_array_equal(0.0, weights[:, WEATHERED])


def test_weights_leave_out_the_zones_of_another_face() -> None:
    weights = styles(zone(), face=UPPER_FACE_INDEX).weights(np.linspace(0.0, 500.0, 101))

    np.testing.assert_array_equal(0.0, weights)


def test_weights_of_overlapping_zones_never_add_up_to_more_than_one() -> None:
    both = styles(zone(), zone("weathered", 100.0))

    totals = np.sum(both.weights(np.linspace(0.0, wall_line().length(), 1001)), axis=-1)

    assert 1.0 == pytest.approx(float(np.max(totals)))


@pytest.mark.parametrize(
    ("weights", "expected"),
    [
        ([[0.0, 0.0]], ("blasted",)),
        ([[1.0, 0.0]], ("sawn",)),
        ([[0.5, 0.0], [1.0, 0.0]], ("blasted", "sawn")),
        ([[0.0, 0.2]], ("blasted", "weathered")),
        ([[0.5, 0.5]], ("sawn", "weathered")),
    ],
)
def test_names_are_the_styles_that_show(weights: list[list[float]], expected: tuple[str, ...]) -> None:
    assert expected == WallStyles.names(np.array(weights))
