from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import TypeVar

import numpy as np

from quarrygen.constants import (
    ANCHOR_NAME_SEPARATOR,
    ANCHOR_START_SUFFIX,
    HEIGHT_GRID_SPACING,
    LAYOUT_ANCHORS_KEY,
    LAYOUT_FEATURES_KEY,
    LAYOUT_FOREST_KEY,
    LAYOUT_MAP_KEY,
    LAYOUT_OUTER_BERM_KEY,
    LAYOUT_PLAYABLE_BOUNDS_KEY,
    LAYOUT_ROADS_KEY,
    LAYOUT_ROCK_GARDEN_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_SAFETY_BERM_KEY,
    LAYOUT_SCREE_COLLAPSE_KEY,
    LAYOUT_WALLS_KEY,
    TRAIL_PATH_NAME,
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
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.faces.wall_lines import wall_lines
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
from quarrygen.services.profile.pit_height_field import PitHeightField, pit_height_field
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.road_carver import GridWindows
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.roads.road_network import (
    RoadNetwork,
    bench_areas,
    heights_with_roads,
    road_areas,
    road_network,
)
from quarrygen.services.roads.road_paths import RoadPaths
from quarrygen.services.rocks.quarry_rocks import QuarryRocks
from quarrygen.services.rocks.rock_garden_fill import RockGardenFill
from quarrygen.services.rocks.rock_piles import RockPlacement
from quarrygen.services.surfaces.surface_map import SurfaceGrid, surface_map
from quarrygen.services.walls.quarry_walls import QuarryWallBuilder
from quarrygen.services.walls.wall_runs import WallGround, WallPlanner
from quarrygen.services.walls.wall_section import WallSection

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
    rocks: tuple[RockPlacement, ...] = ()
    walls: tuple[str, ...] = ()
    rock_garden_rocks: tuple[RockPlacement, ...] = ()


@dataclass(frozen=True, eq=False)
class TerrainResult:
    network: RoadNetwork
    roads: tuple[SurfaceArea, ...]
    lanes: tuple[ClimbLaneGeometry, ...]
    featured: FeatureResult
    outline_distances: FloatArray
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
        return self.build_on(self.terrain())

    def build_on(self, terrain: TerrainResult) -> QuarryBuild:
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
                self._terrain.terrace_coordinate(grid, terrain.outline_distances),
                (
                    *result.featured.areas,
                    *result.trails,
                    *bench_areas(result.network, heights.shape, self._spacing),
                    *result.roads,
                ),
            ),
            self.forest_mask(result, paths),
            self._bounds(),
            anchors,
            self.benchmark_route(result.network, paths, anchors, placer),
            self.lifted(sampler, paths.trail),
            tuple(
                FenceLine(viewpoint.viewpoint.name, self.lifted(sampler, viewpoint.fence))
                for viewpoint in paths.viewpoints
            ),
            self.rocks(result, paths, anchors),
            self.wall_names(result),
            self.rock_garden_rocks(result.featured),
        )

    def rock_garden_rocks(self, featured: FeatureResult) -> tuple[RockPlacement, ...]:
        garden = None if self._layout.features is None else self._layout.features.rock_garden
        if garden is None or garden.boulders is None:
            return ()
        level = _required(featured.garden_level, f"{LAYOUT_FEATURES_KEY}.{LAYOUT_ROCK_GARDEN_KEY}")
        return RockGardenFill(garden, garden.boulders, featured.heights, level, self._spacing).place()

    def wall_names(self, result: TerrainResult) -> tuple[str, ...]:
        if self._layout.walls is None:
            return ()
        return tuple(span.name for span in self.wall_builder(result).spans())

    def wall_builder(self, result: TerrainResult) -> QuarryWallBuilder:
        walls = _required(self._layout.walls, LAYOUT_WALLS_KEY)
        ground = WallGround(self.open_ground(result), result.featured.heights, self._spacing)
        return QuarryWallBuilder(
            walls, self.face_lines(result.network), self._terrain.pit_centre, WallPlanner(walls, ground)
        )

    def rocks(
        self, result: TerrainResult, paths: ForestPaths, anchors: tuple[Anchor, ...]
    ) -> tuple[RockPlacement, ...]:
        if self._layout.rocks is None:
            return ()
        return QuarryRocks(self._layout, self._terrain, self._spacing).place(
            result.featured.heights,
            result.roads,
            result.featured.areas,
            paths,
            anchors,
            self.face_lines(result.network),
            None if self._layout.walls is None else self.wall_builder(result),
        )

    def face_lines(self, network: RoadNetwork) -> tuple[FaceLine, ...]:
        return wall_lines(self._layout, self._terrain, network)

    @staticmethod
    def open_ground(result: TerrainResult) -> BoolArray:
        open_roads = {road.name for road in (*result.network.ramps(), *result.network.links())}
        slopes = (*(lane.lane.name for lane in result.lanes), *result.rubble_slopes)
        open_features = {LAYOUT_SCREE_COLLAPSE_KEY, *slopes}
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
        distances = self._terrain.outline_distances(
            vertex_grid(self._layout.map_size.width, self._layout.map_size.depth, self._spacing)
        )
        carved = heights_with_roads(self._layout, self._spacing, network, distances)
        roads = road_areas(network, carved.shape, self._spacing)
        lanes = climb_lanes(self._layout)
        featured = feature_set(self._layout, roads, carved.shape, self._spacing, lanes, network).apply(carved)
        features = self._layout.features
        rubble = () if features is None else tuple(slope.name for slope in features.rubble_slopes)
        return TerrainResult(network, roads, lanes, featured, distances, rubble_slopes=rubble)

    def with_trail(self, result: TerrainResult, paths: ForestPaths) -> TerrainResult:
        carved = TrailCarver(self._forest(), self._roads().crossfall, self._spacing).carve(
            result.featured.heights,
            paths,
            result.network.carve_order(),
            self.footprints(result.roads, result.featured.heights.shape),
            self.footprints(self.berms(result), result.featured.heights.shape),
        )
        return replace(result, featured=replace(result.featured, heights=carved.heights), trails=carved.areas)

    def forest_paths(self, network: RoadNetwork) -> ForestPaths:
        paths = CurvedPaths(RoadPaths(NormalLines(sample_outline(self._layout.outline))))
        trails = TrailBuilder(network.rim_road.centreline, paths)
        return ForestPathBuilder(trails, ViewpointBuilder(self._top_edge)).build(self._forest())

    def forest_mask(self, result: TerrainResult, paths: ForestPaths) -> UInt8Array:
        shape = result.featured.heights.shape
        mask = ForestMask(
            self._forest(),
            self._roads().rim_road.offset,
            MaskDistance(self._spacing),
            GridWindows(shape, self._spacing),
            (result.network.rim_road, result.network.entrance_road),
        )
        return mask.evaluate(result.outline_distances, self.blocked(result), paths)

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


def quarry_builder(layout: QuarryLayout, spacing: float = HEIGHT_GRID_SPACING) -> QuarryBuilder:
    terrain = pit_height_field(layout)
    lines = NormalLines(sample_outline(layout.outline))
    top_edge = FaceTopEdge(terrain, terrain.pit_centre, lines, NormalLineSearch(lines), RoadPaths(lines))
    return QuarryBuilder(layout, terrain, top_edge, spacing)


def build(layout: QuarryLayout, spacing: float = HEIGHT_GRID_SPACING) -> QuarryBuild:
    return quarry_builder(layout, spacing).build()


def wall_sections(layout: QuarryLayout) -> Iterator[WallSection]:
    builder = quarry_builder(layout)
    return builder.wall_builder(builder.terrain()).sections()
