from dataclasses import dataclass

import numpy as np

from quarrygen.constants import (
    HEIGHT_GRID_SPACING,
    LAYOUT_ENTRANCE_RAMP_KEY,
    LAYOUT_FLOOR_RAMP_KEY,
    LAYOUT_ROADS_KEY,
    LAYOUT_ROOT_NAME,
    LOWER_FACE_INDEX,
    UPPER_FACE_INDEX,
)
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, Ramp, Roads
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import heights, pit_height_field
from quarrygen.services.roads.entrance_road_builder import EntranceRoadBuilder
from quarrygen.services.roads.normal_lines import NormalLines, NormalLineSearch
from quarrygen.services.roads.ramp_bench import Bench, BenchBuilder
from quarrygen.services.roads.ramp_builder import RampBuilder, RampRoads, RampSpec
from quarrygen.services.roads.ring_roads import RingRoadBuilder
from quarrygen.services.roads.road import Road
from quarrygen.services.roads.road_carver import RoadCarver
from quarrygen.services.roads.road_footprint import RoadFootprint, SurfaceArea
from quarrygen.services.roads.road_paths import RoadPaths


@dataclass(frozen=True, eq=False)
class RoadNetwork:
    rim_road: Road
    entrance_road: Road
    shelf_loop: Road
    entrance_ramp: RampRoads
    floor_ramp: RampRoads
    benches: tuple[Bench, ...] = ()

    def ramps(self) -> tuple[Road, ...]:
        return self.entrance_ramp.ramp, self.floor_ramp.ramp

    def links(self) -> tuple[Road, ...]:
        links = (self.entrance_ramp.top_link, self.entrance_ramp.foot_link, self.floor_ramp.top_link)
        return tuple(link for link in links if link is not None)

    def carve_order(self) -> tuple[Road, ...]:
        return (self.entrance_road, self.rim_road, self.shelf_loop, *self.links(), *self.ramps())

    def carved_roads(self) -> tuple[Road, ...]:
        if not self.benches:
            return self.carve_order()
        return (self.entrance_road, self.rim_road, self.shelf_loop, *(bench.road for bench in self.benches))

    def resurfaced_roads(self) -> tuple[Road, ...]:
        return self.carve_order() if self.benches else ()

    def surface_order(self) -> tuple[Road, ...]:
        return (self.rim_road, self.entrance_road, self.shelf_loop, *self.links(), *self.ramps())

    def junctions(self) -> tuple[tuple[str, str], ...]:
        return tuple(
            (first.name, second.name)
            for first, second in (
                (self.entrance_road, self.rim_road),
                *self._ramp_junctions(self.rim_road, self.entrance_ramp, self.shelf_loop),
                *self._ramp_junctions(self.shelf_loop, self.floor_ramp, None),
            )
        )

    @staticmethod
    def _ramp_junctions(top_road: Road, ramp: RampRoads, foot_road: Road | None) -> tuple[tuple[Road, Road], ...]:
        junctions = ((top_road, ramp.top_link), (ramp.top_link, ramp.ramp))
        if ramp.foot_link is None or foot_road is None:
            return junctions
        return (*junctions, (ramp.ramp, ramp.foot_link), (ramp.foot_link, foot_road))


class RoadNetworkBuilder:
    def __init__(
        self,
        roads: Roads,
        shelf_height: float,
        ring_roads: RingRoadBuilder,
        entrance_roads: EntranceRoadBuilder,
        ramps: RampBuilder,
    ) -> None:
        self._roads = roads
        self._shelf_height = shelf_height
        self._ring_roads = ring_roads
        self._entrance_roads = entrance_roads
        self._ramps = ramps

    def build(self) -> RoadNetwork:
        rim_road = self._ring_roads.rim_road()
        shelf_loop = self._ring_roads.shelf_loop(self._shelf_height)
        entrance = self._spec(LAYOUT_ENTRANCE_RAMP_KEY, self._roads.entrance_ramp, UPPER_FACE_INDEX)
        floor = self._spec(LAYOUT_FLOOR_RAMP_KEY, self._roads.floor_ramp, LOWER_FACE_INDEX)
        entrance_ramp = self._ramps.build(entrance, rim_road, shelf_loop)
        floor_ramp = self._ramps.build(floor, shelf_loop)
        return RoadNetwork(
            rim_road.road,
            self._entrance_roads.build(rim_road.road),
            shelf_loop.road,
            entrance_ramp,
            floor_ramp,
            self._benches(((entrance, entrance_ramp), (floor, floor_ramp))),
        )

    def _benches(self, ramps: tuple[tuple[RampSpec, RampRoads], ...]) -> tuple[Bench, ...]:
        if self._roads.ramp_bench is None:
            return ()
        builder = BenchBuilder(self._roads.ramp_bench)
        return tuple(builder.build(spec, roads) for spec, roads in ramps)

    def _spec(self, name: str, ramp: Ramp, face: int) -> RampSpec:
        surfaces = self._roads.surfaces
        return RampSpec(name, ramp, face, surfaces.ramp, surfaces.road, self._roads.link_length)


class RoadNetworkCarver:
    def __init__(self, carver: RoadCarver, footprint: RoadFootprint) -> None:
        self._carver = carver
        self._footprint = footprint

    def carve(self, heights: FloatArray, network: RoadNetwork) -> FloatArray:
        carved = heights
        protected = np.zeros(heights.shape, dtype=np.bool_)
        for road in network.carved_roads():
            carved = self._carver.carve(carved, road, protected)
            protected |= self._footprint.area(road).mask
        for road in network.resurfaced_roads():
            carved = self._carver.resurface(carved, road)
        return carved


def road_network(layout: QuarryLayout) -> RoadNetwork:
    roads = _roads(layout)
    terrain = pit_height_field(layout)
    lines = NormalLines(sample_outline(layout.outline))
    search = NormalLineSearch(lines)
    paths = RoadPaths(lines)
    return RoadNetworkBuilder(
        roads,
        terrain.shelf_height,
        RingRoadBuilder(roads, terrain, lines, search, paths),
        EntranceRoadBuilder(roads, terrain, paths),
        RampBuilder(terrain, lines, search, paths),
    ).build()


def heights_with_roads(
    layout: QuarryLayout,
    spacing: float = HEIGHT_GRID_SPACING,
    network: RoadNetwork | None = None,
    outline_distances: FloatArray | None = None,
) -> FloatArray:
    roads = _roads(layout)
    bare = heights(layout, spacing, outline_distances)
    carver = RoadNetworkCarver(RoadCarver(roads.crossfall, roads.shoulder, spacing), RoadFootprint(bare.shape, spacing))
    return carver.carve(bare, network or road_network(layout))


def road_areas(
    network: RoadNetwork, shape: tuple[int, ...], spacing: float = HEIGHT_GRID_SPACING
) -> tuple[SurfaceArea, ...]:
    footprint = RoadFootprint(shape, spacing)
    return tuple(footprint.area(road) for road in network.surface_order())


def bench_areas(
    network: RoadNetwork, shape: tuple[int, ...], spacing: float = HEIGHT_GRID_SPACING
) -> tuple[SurfaceArea, ...]:
    footprint = RoadFootprint(shape, spacing)
    return tuple(footprint.area(bench.road) for bench in network.benches)


def _roads(layout: QuarryLayout) -> Roads:
    if layout.roads is None:
        raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_ROADS_KEY}", "missing")
    return layout.roads
