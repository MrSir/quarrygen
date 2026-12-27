from dataclasses import dataclass, replace
from typing import TypeVar

import numpy as np

from quarrygen.constants import (
    ANCHOR_NAME_SEPARATOR,
    ANCHOR_START_SUFFIX,
    BANK_AREA_SUFFIX,
    HEIGHT_GRID_SPACING,
    LAYOUT_ANCHORS_KEY,
    LAYOUT_CUT_FACES_KEY,
    LAYOUT_FOREST_KEY,
    LAYOUT_MAP_KEY,
    LAYOUT_OUTER_BERM_KEY,
    LAYOUT_PLAYABLE_BOUNDS_KEY,
    LAYOUT_ROADS_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_SAFETY_BERM_KEY,
    LAYOUT_SCREE_COLLAPSE_KEY,
    LAYOUT_TERRACE_KEY,
    LOWER_FACE_INDEX,
    TRAIL_PATH_NAME,
    UPPER_FACE_INDEX,
)
from quarrygen.services.anchors.anchor import Anchor, AnchorPlacer
from quarrygen.services.anchors.area_anchors import (
    ClimbAnchors,
    CourseAnchors,
    EntranceAnchorBuilder,
    PickUpAnchors,
    StartSlopeCheck,
    ViewpointAnchors,
)
from quarrygen.services.anchors.benchmark_route import BenchmarkRouteBuilder, RoutePath
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry
from quarrygen.services.climbs.climb_lanes import climb_lanes
from quarrygen.services.faces.face_lines import FaceLine, FaceLineSurveyor
from quarrygen.services.faces.face_placement import BlockedGround, FacePiecePlacer, FacePlacement, FaceWall
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.features.features import feature_set
from quarrygen.services.features.scree_collapse import FaceTopEdge
from quarrygen.services.forest.forest_mask import (
    ForestMask,
    ForestPathBuilder,
    ForestPaths,
    TrailBuilder,
    ViewpointBuilder,
)
from quarrygen.services.forest.trail_carver import TrailCarver
from quarrygen.services.forest.trail_paths import CurvedPaths
from quarrygen.services.geometry.arrays import BoolArray, FloatArray, UInt8Array
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.geometry.mask_distance import MaskDistance
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import Anchors, Forest, PlayableBounds, QuarryLayout, Roads
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.outline.signed_distance import SignedDistanceField
from quarrygen.services.profile.pit_height_field import PitHeightField, pit_height_field
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.road_carver import GridWindows
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import RoadNetwork, heights_with_roads, road_areas, road_network
from quarrygen.services.roads.road_paths import RoadPaths
from quarrygen.services.rocks.quarry_rocks import QuarryRocks
from quarrygen.services.rocks.rock_piles import RockPlacement
from quarrygen.services.surfaces.surface_map import SurfaceGrid, surface_map

SectionT = TypeVar("SectionT")


@dataclass(frozen=True, eq=False)
class FenceLine:
    name: str
    points: FloatArray


@dataclass(frozen=True, eq=False)
class QuarryBuild:
    spacing: float
    heights: FloatArray
    surfaces: SurfaceGrid
    forest_mask: UInt8Array
    playable_bounds: PlayableBounds
    anchors: tuple[Anchor, ...]
    benchmark_route: tuple[Anchor, ...]
    trail: FloatArray
    fences: tuple[FenceLine, ...]
    cut_faces: tuple[FacePlacement, ...] = ()
    toe_walls: tuple[FaceWall, ...] = ()
    rocks: tuple[RockPlacement, ...] = ()


@dataclass(frozen=True, eq=False)
class TerrainResult:
    network: RoadNetwork
    roads: tuple[SurfaceArea, ...]
    lanes: tuple[ClimbLaneGeometry, ...]
    featured: FeatureResult
    trails: tuple[SurfaceArea, ...] = ()
    rubble_slopes: tuple[str, ...] = ()


class QuarryBuilder:
    def __init__(
        self,
        layout: QuarryLayout,
        terrain: PitHeightField,
        top_edge: FaceTopEdge,
        spacing: float = HEIGHT_GRID_SPACING,
    ) -> None:
        self._layout = layout
        self._terrain = terrain
        self._top_edge = top_edge
        self._spacing = spacing

    def build(self) -> QuarryBuild:
        terrain = self.terrain()
        paths = self.forest_paths(terrain.network)
        result = self.with_trail(terrain, paths)
        heights = result.featured.heights
        grid = vertex_grid(self._layout.map_size.width, self._layout.map_size.depth, self._spacing)
        placer = AnchorPlacer(heights, self._spacing)
        anchors = self.anchors(result, paths, placer)
        sampler = GridSampler(heights, self._spacing)
        return QuarryBuild(
            self._spacing,
            heights,
            surface_map(
                self._layout,
                self._terrain.terrace_coordinate(grid),
                result.featured.areas + result.trails + result.roads,
            ),
            self.forest_mask(grid, result, paths),
            self._bounds(),
            anchors,
            self.benchmark_route(result.network, paths, anchors, placer),
            self.lifted(sampler, paths.trail),
            tuple(
                FenceLine(viewpoint.viewpoint.name, self.lifted(sampler, viewpoint.fence))
                for viewpoint in paths.viewpoints
            ),
            self.cut_faces(result),
            self.toe_walls(result),
            self.rocks(result, paths, anchors),
        )

    def cut_faces(self, result: TerrainResult) -> tuple[FacePlacement, ...]:
        if self._layout.cut_faces is None:
            return ()
        placer = self.face_placer(result)
        return tuple(placement for face, line in enumerate(self.face_lines()) for placement in placer.place(line, face))

    def toe_walls(self, result: TerrainResult) -> tuple[FaceWall, ...]:
        if self._layout.cut_faces is None:
            return ()
        placer = self.face_placer(result)
        return tuple(wall for line in self.face_lines() for wall in placer.walls(line))

    def rocks(
        self, result: TerrainResult, paths: ForestPaths, anchors: tuple[Anchor, ...]
    ) -> tuple[RockPlacement, ...]:
        if self._layout.rocks is None:
            return ()
        return QuarryRocks(self._layout, self._terrain, self._spacing).place(
            result.featured.heights, result.roads, result.featured.areas, paths, anchors, self.face_lines()
        )

    def face_lines(self) -> tuple[FaceLine, ...]:
        lines = NormalLines(sample_outline(self._layout.outline))
        surveyor = FaceLineSurveyor(
            self._terrain,
            lines,
            NormalLineSearch(lines),
            _required(self._layout.terrace, LAYOUT_TERRACE_KEY).face_rounding,
        )
        return tuple(surveyor.survey(face) for face in (UPPER_FACE_INDEX, LOWER_FACE_INDEX))

    def face_placer(self, result: TerrainResult) -> FacePiecePlacer:
        return FacePiecePlacer(
            _required(self._layout.cut_faces, LAYOUT_CUT_FACES_KEY),
            BlockedGround(self.open_ground(result), self._spacing),
            GridSampler(result.featured.heights, self._spacing),
        )

    @staticmethod
    def open_ground(result: TerrainResult) -> BoolArray:
        open_roads = {road.name for road in (*result.network.ramps(), *result.network.links())}
        slopes = (*(lane.lane.name for lane in result.lanes), *result.rubble_slopes)
        open_features = {LAYOUT_SCREE_COLLAPSE_KEY, *slopes, *(name + BANK_AREA_SUFFIX for name in slopes)}
        mask = np.zeros(result.featured.heights.shape, dtype=np.bool_)
        for area in result.roads:
            if area.name in open_roads:
                mask |= area.mask
        for area in result.featured.areas:
            if area.name in open_features:
                mask |= area.mask
        return mask

    def terrain(self) -> TerrainResult:
        network = road_network(self._layout)
        carved = heights_with_roads(self._layout, self._spacing, network)
        roads = road_areas(network, carved.shape, self._spacing)
        lanes = climb_lanes(self._layout)
        featured = feature_set(self._layout, roads, carved.shape, self._spacing, lanes).apply(carved)
        features = self._layout.features
        rubble = () if features is None else tuple(slope.name for slope in features.rubble_slopes)
        return TerrainResult(network, roads, lanes, featured, rubble_slopes=rubble)

    def with_trail(self, result: TerrainResult, paths: ForestPaths) -> TerrainResult:
        carved = TrailCarver(self._forest(), self._roads().crossfall, self._spacing).carve(
            result.featured.heights,
            paths,
            result.network.carve_order(),
            self.footprints(result.roads, result.featured.heights.shape),
            self.footprints(self.berms(result), result.featured.heights.shape),
        )
        return replace(result, featured=FeatureResult(carved.heights, result.featured.areas), trails=carved.areas)

    def forest_paths(self, network: RoadNetwork) -> ForestPaths:
        paths = CurvedPaths(RoadPaths(NormalLines(sample_outline(self._layout.outline))))
        trails = TrailBuilder(network.rim_road.centreline, paths)
        return ForestPathBuilder(trails, ViewpointBuilder(self._top_edge)).build(self._forest())

    def forest_mask(self, grid: FloatArray, result: TerrainResult, paths: ForestPaths) -> UInt8Array:
        shape = result.featured.heights.shape
        mask = ForestMask(
            self._forest(),
            self._roads().rim_road.offset,
            MaskDistance(self._spacing),
            GridWindows(shape, self._spacing),
            (result.network.rim_road, result.network.entrance_road),
        )
        distances = SignedDistanceField(sample_outline(self._layout.outline)).evaluate(grid)
        return mask.evaluate(distances, self.blocked(result), paths)

    @staticmethod
    def berms(result: TerrainResult) -> tuple[SurfaceArea, ...]:
        names = (LAYOUT_SAFETY_BERM_KEY, LAYOUT_OUTER_BERM_KEY)
        return tuple(area for area in result.featured.areas if area.name in names)

    @staticmethod
    def footprints(areas: tuple[SurfaceArea, ...], shape: tuple[int, ...]) -> BoolArray:
        mask = np.zeros(shape, dtype=np.bool_)
        for area in areas:
            mask |= area.mask
        return mask

    @staticmethod
    def blocked(result: TerrainResult) -> BoolArray:
        return QuarryBuilder.footprints(result.roads + QuarryBuilder.berms(result), result.featured.heights.shape)

    def anchors(self, result: TerrainResult, paths: ForestPaths, placer: AnchorPlacer) -> tuple[Anchor, ...]:
        anchors = self._anchors()
        features = self._layout.features
        heaps = () if features is None else features.spoil_heaps.heaps
        climbs = tuple(anchor for lane in result.lanes for anchor in ClimbAnchors(placer).build(lane))
        courses = tuple(anchor for course in anchors.courses for anchor in CourseAnchors(placer).build(course))
        StartSlopeCheck(placer, anchors.start_max_slope).check(self.starts(result.lanes, anchors, climbs + courses))
        return (
            *climbs,
            *courses,
            *PickUpAnchors(placer, heaps).build(anchors.pick_up),
            *EntranceAnchorBuilder(placer, result.network.entrance_road).build(anchors.entrance),
            *(ViewpointAnchors(placer, self._terrain.pit_centre).build(viewpoint) for viewpoint in paths.viewpoints),
            *(ViewpointAnchors(placer, self._terrain.pit_centre).sign(viewpoint) for viewpoint in paths.viewpoints),
        )

    @staticmethod
    def starts(
        lanes: tuple[ClimbLaneGeometry, ...], anchors: Anchors, placed: tuple[Anchor, ...]
    ) -> tuple[Anchor, ...]:
        names = {lane.lane.name + ANCHOR_START_SUFFIX for lane in lanes} | {
            course.name + ANCHOR_NAME_SEPARATOR + course.points[0].name for course in anchors.courses
        }
        return tuple(anchor for anchor in placed if anchor.name in names)

    def benchmark_route(
        self, network: RoadNetwork, paths: ForestPaths, anchors: tuple[Anchor, ...], placer: AnchorPlacer
    ) -> tuple[Anchor, ...]:
        routes = {road.name: RoutePath(road.centreline, road.is_closed()) for road in network.carve_order()}
        routes[TRAIL_PATH_NAME] = RoutePath(paths.trail, False)
        return BenchmarkRouteBuilder(routes, anchors, placer).build(self._anchors().benchmark_route)

    @staticmethod
    def lifted(sampler: GridSampler, points: FloatArray) -> FloatArray:
        return np.column_stack([points, sampler.sample(points)])

    def _forest(self) -> Forest:
        return _required(self._layout.forest, LAYOUT_FOREST_KEY)

    def _bounds(self) -> PlayableBounds:
        return _required(self._layout.playable_bounds, f"{LAYOUT_MAP_KEY}.{LAYOUT_PLAYABLE_BOUNDS_KEY}")

    def _anchors(self) -> Anchors:
        return _required(self._layout.anchors, LAYOUT_ANCHORS_KEY)

    def _roads(self) -> Roads:
        return _required(self._layout.roads, LAYOUT_ROADS_KEY)


def _required(section: SectionT | None, key: str) -> SectionT:
    if section is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{key}", "missing")
    return section


def build(layout: QuarryLayout, spacing: float = HEIGHT_GRID_SPACING) -> QuarryBuild:
    terrain = pit_height_field(layout)
    lines = NormalLines(sample_outline(layout.outline))
    top_edge = FaceTopEdge(terrain, terrain.pit_centre, lines, NormalLineSearch(lines), RoadPaths(lines))
    return QuarryBuilder(layout, terrain, top_edge, spacing).build()
