import numpy as np

from quarrygen.constants import HEIGHT_GRID_SPACING, LAYOUT_ROOT_NAME, LAYOUT_TERRACE_KEY
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.geometry.polygon import polar_angles, polygon_centroid
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import EdgeNoise, Hillside, QuarryLayout, Terrace
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.outline.signed_distance import SignedDistanceField
from quarrygen.services.profile.hillside_plane import HillsidePlane
from quarrygen.services.profile.rounded_ramp import RoundedRamp
from quarrygen.services.profile.shelf_width_profile import ShelfWidthProfile
from quarrygen.services.profile.terrace_profile import TerraceProfile
from quarrygen.services.profile.value_noise import ValueNoise2D


class PitHeightField:
    def __init__(
        self,
        terrace: Terrace,
        distance_field: SignedDistanceField,
        pit_centre: FloatArray,
        shelf_widths: ShelfWidthProfile,
        hillside: HillsidePlane,
        profile: TerraceProfile,
        distance_noise: ValueNoise2D,
        face_noise: ValueNoise2D,
    ) -> None:
        self._terrace = terrace
        self._distance_field = distance_field
        self._pit_centre = pit_centre
        self._shelf_widths = shelf_widths
        self._hillside = hillside
        self._profile = profile
        self._distance_noise = distance_noise
        self._face_noise = face_noise

    def evaluate(self, points: FloatArray) -> FloatArray:
        distance = self._distance_field.evaluate(points) + self._distance_noise.evaluate(points)
        shelf_widths = self._shelf_widths.evaluate(polar_angles(points, self._pit_centre))
        upper_bench = self._terrace.bench_heights[0] + self._hillside.rise(points)
        lower_bench = np.full_like(upper_bench, self._terrace.bench_heights[1])
        profile_height = self._profile.height(distance, shelf_widths, upper_bench, lower_bench)
        face_weight = self._profile.face_weight(distance, shelf_widths, upper_bench, lower_bench)
        return self._terrace.floor_height + profile_height + face_weight * self._face_noise.evaluate(points)


def pit_height_field(layout: QuarryLayout) -> PitHeightField:
    if layout.terrace is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_TERRACE_KEY}", "missing")
    polyline = sample_outline(layout.outline)
    edge_noise = layout.edge_noise or EdgeNoise.silent()
    return PitHeightField(
        layout.terrace,
        SignedDistanceField(polyline),
        polygon_centroid(polyline),
        ShelfWidthProfile(layout.terrace.shelf_width),
        HillsidePlane.through_lowest_vertex(layout.hillside or Hillside.flat(), polyline),
        TerraceProfile(layout.terrace.face_slope, RoundedRamp(layout.terrace.face_rounding)),
        ValueNoise2D(edge_noise.distance),
        ValueNoise2D(edge_noise.face),
    )


def heights(layout: QuarryLayout, spacing: float = HEIGHT_GRID_SPACING) -> FloatArray:
    grid = vertex_grid(layout.map_size.width, layout.map_size.depth, spacing)
    return pit_height_field(layout).evaluate(grid)
