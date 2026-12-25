import numpy as np
import pytest

from quarrygen.constants import OUTLINE_SAMPLE_SPACING
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.outline.outline_sampler import sample_outline
from tests.constants.layout import (
    CIRCLE_CENTRE,
    CIRCLE_RADIUS,
    CIRCLE_SAMPLING_TOLERANCE,
    COARSE_SPACING,
    CONTROL_POINT_TOLERANCE,
    SPACING_MIN_SHARE,
    SPACING_TOLERANCE,
)

LAYOUT_FIXTURES = ["circle_layout", "rounded_rectangle_layout"]
SPACINGS = [OUTLINE_SAMPLE_SPACING, COARSE_SPACING]


@pytest.mark.parametrize("layout_fixture", LAYOUT_FIXTURES)
def test_sample_outline_passes_through_every_control_point(layout_fixture: str, request: pytest.FixtureRequest) -> None:
    layout: QuarryLayout = request.getfixturevalue(layout_fixture)
    polyline = sample_outline(layout.outline)

    nearest = [np.min(np.linalg.norm(polyline - point, axis=1)) for point in layout.outline]

    np.testing.assert_allclose(np.zeros(len(layout.outline)), nearest, atol=CONTROL_POINT_TOLERANCE)


@pytest.mark.parametrize("layout_fixture", LAYOUT_FIXTURES)
def test_sample_outline_is_closed(layout_fixture: str, request: pytest.FixtureRequest) -> None:
    layout: QuarryLayout = request.getfixturevalue(layout_fixture)

    polyline = sample_outline(layout.outline)

    np.testing.assert_array_equal(polyline[0], polyline[-1])
    np.testing.assert_array_equal(layout.outline[0], polyline[0])


@pytest.mark.parametrize("layout_fixture", LAYOUT_FIXTURES)
@pytest.mark.parametrize("spacing", SPACINGS)
def test_sample_outline_keeps_the_spacing(spacing: float, layout_fixture: str, request: pytest.FixtureRequest) -> None:
    layout: QuarryLayout = request.getfixturevalue(layout_fixture)

    lengths = np.linalg.norm(np.diff(sample_outline(layout.outline, spacing), axis=0), axis=1)

    assert float(np.max(lengths)) <= spacing + SPACING_TOLERANCE
    assert float(np.min(lengths)) >= spacing * SPACING_MIN_SHARE


def test_sample_outline_follows_the_circle(circle_layout: QuarryLayout) -> None:
    radii = np.linalg.norm(sample_outline(circle_layout.outline) - np.asarray(CIRCLE_CENTRE), axis=1)

    np.testing.assert_allclose(np.full(len(radii), CIRCLE_RADIUS), radii, atol=CIRCLE_SAMPLING_TOLERANCE)


def test_sample_outline_finer_spacing_adds_vertices(circle_layout: QuarryLayout) -> None:
    assert len(sample_outline(circle_layout.outline, COARSE_SPACING)) < len(sample_outline(circle_layout.outline))
