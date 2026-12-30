import numpy as np

from quarrygen.constants import (
    BERM_CROSSING_ROADS,
    HEIGHT_GRID_SPACING,
    LAYOUT_FEATURES_KEY,
    LAYOUT_MAP_KEY,
    LAYOUT_PLAYABLE_BOUNDS_KEY,
    LAYOUT_ROOT_NAME,
)
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry
from quarrygen.services.climbs.climb_lanes import ClimbLaneFeature, ClimbLaneSurveyor, climb_lanes
from quarrygen.services.faces.wall_lines import cut_lips
from quarrygen.services.features.feature import Feature, FeatureResult
from quarrygen.services.features.lobe_hollow import LobeHollowFeature
from quarrygen.services.features.outer_berm import OuterBermFeature
from quarrygen.services.features.ramp_edge_depths import CutEdge, CutStartGaps, RampEdgeDepths
from quarrygen.services.features.rock_garden import RockGardenFeature
from quarrygen.services.features.rubble_slope import RubbleSlopeFeature, RubbleSlopeGeometry, RubbleSlopeSurveyor
from quarrygen.services.features.safety_berm import BermGaps, EdgeDepthSource, RampGaps, SafetyBermFeature
from quarrygen.services.features.scree_collapse import EdgeSection, FaceTopEdge, ScreeCollapseFeature
from quarrygen.services.features.spoil_heap import SpoilHeapFeature
from quarrygen.services.features.start_pad import StartPadFeature
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.geometry.mask_distance import MaskDistance, SmoothMaskDistance
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import EdgeNoise, Features, PlayableBounds, QuarryLayout
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import PitHeightField, pit_height_field
from quarrygen.services.profile.rounded_ramp import RoundedRamp
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.road_carver import GridWindows
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import RoadNetwork, heights_with_roads, road_areas, road_network
from quarrygen.services.roads.road_paths import RoadPaths


class FeatureSet:
    def __init__(self, features: tuple[Feature, ...]) -> None:
        self._features = features

    def apply(self, heights: FloatArray) -> FeatureResult:
        result = FeatureResult(heights, ())
        for feature in self._features:
            applied = feature.apply(result.heights)
            result = FeatureResult(
                applied.heights,
                result.areas + applied.areas,
                result.garden_level if applied.garden_level is None else applied.garden_level,
            )
        return result


class FeatureSetBuilder:
    def __init__(
        self,
        layout: QuarryLayout,
        features: Features,
        terrain: PitHeightField,
        windows: GridWindows,
        top_edge: FaceTopEdge,
        distance: MaskDistance,
        spacing: float = HEIGHT_GRID_SPACING,
        lanes: tuple[ClimbLaneGeometry, ...] = (),
        rubble_slopes: tuple[RubbleSlopeGeometry, ...] = (),
        ramps: tuple[SurfaceArea, ...] = (),
        cuts: tuple[CutEdge, ...] = (),
    ) -> None:
        self._layout = layout
        self._features = features
        self._terrain = terrain
        self._windows = windows
        self._top_edge = top_edge
        self._distance = distance
        self._spacing = spacing
        self._lanes = lanes
        self._rubble_slopes = rubble_slopes
        self._ramps = ramps
        self._cuts = cuts

    def build(self, road_mask: BoolArray) -> FeatureSet:
        features = self._features
        scree = self._scree_section()
        lanes = self._climb_lanes(road_mask)
        rubble = tuple(RubbleSlopeFeature(geometry, self._windows) for geometry in self._rubble_slopes)
        return FeatureSet((
            LobeHollowFeature(features.lobe_hollow, self._windows),
            self._scree_collapse(scree),
            *self._spoil_heaps(),
            StartPadFeature(features.start_pad, self._windows, self._spacing),
            *self._rock_garden(),
            *rubble,
            *lanes,
            self._safety_berm(
                road_mask | self._scree_gap(scree, road_mask.shape) | self._slope_gaps((*lanes, *rubble), road_mask)
            ),
            self._outer_berm(road_mask),
        ))

    def _rock_garden(self) -> tuple[RockGardenFeature, ...]:
        garden = self._features.rock_garden
        if garden is None:
            return ()
        return (RockGardenFeature(garden, self._terrain, self._windows, self._spacing),)

    def _climb_lanes(self, road_mask: BoolArray) -> tuple[ClimbLaneFeature, ...]:
        return tuple(
            ClimbLaneFeature(geometry, self._distance.evaluate(road_mask, geometry.lane.blend), self._windows)
            for geometry in self._lanes
        )

    @staticmethod
    def _slope_gaps(slopes: tuple[ClimbLaneFeature | RubbleSlopeFeature, ...], road_mask: BoolArray) -> BoolArray:
        mask = np.zeros(road_mask.shape, dtype=np.bool_)
        for slope in slopes:
            mask |= slope.gap_mask(road_mask.shape)
        return mask

    def _scree_section(self) -> EdgeSection:
        scree = self._features.scree_collapse
        return self._top_edge.section(scree.angle_degrees, scree.face, scree.top_width)

    def _scree_gap(self, section: EdgeSection, shape: tuple[int, ...]) -> BoolArray:
        berm = self._features.safety_berm
        reach = berm.width / 2.0 + abs(berm.edge_offset(self._features.scree_collapse.face))
        window = self._windows.around(section.polyline(), reach)
        mask = np.zeros(shape, dtype=np.bool_)
        mask[window.rows, window.columns] = section.near(window.points, reach)
        return mask

    def _outer_berm(self, road_mask: BoolArray) -> OuterBermFeature:
        berm = self._features.outer_berm
        return OuterBermFeature(
            berm,
            self._bounds(),
            vertex_grid(self._layout.map_size.width, self._layout.map_size.depth, self._spacing),
            BermGaps(berm.gap_taper, self._distance).factor(road_mask),
        )

    def _bounds(self) -> PlayableBounds:
        if self._layout.playable_bounds is None:
            raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_MAP_KEY}.{LAYOUT_PLAYABLE_BOUNDS_KEY}", "missing")
        return self._layout.playable_bounds

    def _scree_collapse(self, section: EdgeSection) -> ScreeCollapseFeature:
        scree = self._features.scree_collapse
        return ScreeCollapseFeature(
            scree,
            section,
            self._terrain,
            self._terrain.face_bottom(scree.face),
            self._windows,
            self._spacing,
        )

    def _spoil_heaps(self) -> tuple[SpoilHeapFeature, ...]:
        heaps = self._features.spoil_heaps
        ramp = RoundedRamp(heaps.rounding)
        return tuple(SpoilHeapFeature(heap, heaps.surface, ramp, self._windows) for heap in heaps.heaps)

    def _safety_berm(self, road_mask: BoolArray) -> SafetyBermFeature:
        berm = self._features.safety_berm
        noise = (self._layout.edge_noise or EdgeNoise.silent()).distance.amplitude
        widest = max((cut.setback for cut in self._cuts), default=0.0)
        reach = berm.width / 2.0 + abs(berm.rim_offset) + noise + self._spacing + widest
        starts = CutStartGaps(self._cuts, berm.width / 2.0 + abs(berm.rim_offset), berm.ramp_taper, self._windows)
        return SafetyBermFeature(
            berm,
            self._berm_edges(reach),
            sample_outline(self._layout.outline),
            reach,
            np.minimum(BermGaps(berm.gap_taper, self._distance).factor(road_mask), starts.factor(road_mask.shape)),
            RampGaps(
                _union(self._ramps, road_mask.shape), berm.ramp_taper, berm.height, SmoothMaskDistance(self._spacing)
            ),
            self._windows,
        )

    def _berm_edges(self, reach: float) -> EdgeDepthSource:
        return RampEdgeDepths(self._terrain, self._cuts, reach) if self._cuts else self._terrain


def feature_set(
    layout: QuarryLayout,
    areas: tuple[SurfaceArea, ...],
    shape: tuple[int, ...],
    spacing: float = HEIGHT_GRID_SPACING,
    lanes: tuple[ClimbLaneGeometry, ...] | None = None,
    network: RoadNetwork | None = None,
) -> FeatureSet:
    features = _features(layout)
    terrain = pit_height_field(layout)
    lines = NormalLines(sample_outline(layout.outline))
    surveyor = RubbleSlopeSurveyor(terrain, ClimbLaneSurveyor(terrain, lines))
    builder = FeatureSetBuilder(
        layout,
        features,
        terrain,
        GridWindows(shape, spacing),
        FaceTopEdge(terrain, terrain.pit_centre, lines, NormalLineSearch(lines), RoadPaths(lines)),
        MaskDistance(spacing),
        spacing,
        _lanes(layout) if lanes is None else lanes,
        tuple(surveyor.survey(slope) for slope in features.rubble_slopes),
        tuple(area for area in areas if area.name in BERM_CROSSING_ROADS),
        tuple(CutEdge(lip) for lip in cut_lips(layout, terrain, network or road_network(layout))),
    )
    return builder.build(_union(areas, shape))


def apply(
    heights: FloatArray,
    layout: QuarryLayout,
    areas: tuple[SurfaceArea, ...] | None = None,
    spacing: float = HEIGHT_GRID_SPACING,
    network: RoadNetwork | None = None,
) -> FeatureResult:
    roads = network or road_network(layout)
    surfaces = road_areas(roads, heights.shape, spacing) if areas is None else areas
    return feature_set(layout, surfaces, heights.shape, spacing, network=roads).apply(heights)


def quarry_heights(layout: QuarryLayout, spacing: float = HEIGHT_GRID_SPACING) -> FeatureResult:
    network = road_network(layout)
    carved = heights_with_roads(layout, spacing, network)
    roads = road_areas(network, carved.shape, spacing)
    featured = apply(carved, layout, roads, spacing, network)
    return FeatureResult(featured.heights, roads + featured.areas, featured.garden_level)


def _lanes(layout: QuarryLayout) -> tuple[ClimbLaneGeometry, ...]:
    if layout.climbs is None:
        return ()
    return climb_lanes(layout)


def _union(areas: tuple[SurfaceArea, ...], shape: tuple[int, ...]) -> BoolArray:
    mask = np.zeros(shape, dtype=np.bool_)
    for area in areas:
        mask |= area.mask
    return mask


def _features(layout: QuarryLayout) -> Features:
    if layout.features is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_FEATURES_KEY}", "missing")
    return layout.features
