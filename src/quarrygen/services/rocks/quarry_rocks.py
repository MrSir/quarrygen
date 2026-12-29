from collections.abc import Iterator, Sequence

import numpy as np

from quarrygen.constants import (
    ANCHOR_START_SUFFIX,
    LAYOUT_ANCHORS_KEY,
    LAYOUT_FEATURES_KEY,
    LAYOUT_FOREST_KEY,
    LAYOUT_LOBE_HOLLOW_KEY,
    LAYOUT_ROCKS_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_START_PAD_KEY,
    LAYOUT_WALLS_KEY,
    LOBE_MUD_AREA_SUFFIX,
    LOBE_WATER_AREA_SUFFIX,
    LOWER_FACE_INDEX,
    TERRACE_FACE_COORDINATES,
)
from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.forest.forest_mask import ForestPaths
from quarrygen.services.geometry.arrays import BoolArray, FloatArray
from quarrygen.services.layout.layout_fields import LayoutFormatError
from quarrygen.services.layout.quarry_layout import QuarryLayout, Rocks, SpoilHeap
from quarrygen.services.outline.outline_sampler import sample_outline
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.road_carver import GridWindows, near_polyline
from quarrygen.services.roads.road_footprint import SurfaceArea
from quarrygen.services.rocks.foot_rubble import FootRubbleLayer, WallFeet
from quarrygen.services.rocks.rock_ground import KeepOut, RockGround
from quarrygen.services.rocks.rock_piles import RockDropper, RockPiles, RockPlacement


class QuarryRocks:
    def __init__(self, layout: QuarryLayout, terrain: PitHeightField, spacing: float) -> None:
        self._layout = layout
        self._terrain = terrain
        self._spacing = spacing

    def place(
        self,
        heights: FloatArray,
        roads: Sequence[SurfaceArea],
        features: Sequence[SurfaceArea],
        paths: ForestPaths,
        anchors: tuple[Anchor, ...],
        lines: tuple[FaceLine, ...],
        walls: WallFeet | None,
    ) -> tuple[RockPlacement, ...]:
        rocks = self.rocks()
        dropper = RockDropper(rocks, self.ground(heights, roads, features, paths, anchors))
        piles = RockPiles(rocks, dropper)
        outline = sample_outline(self._layout.outline)
        return (
            *piles.toe(lines),
            *piles.heaps(self.heaps(rocks)),
            *piles.floor(outline.min(axis=0), outline.max(axis=0), self.on_floor),
            *self.foot_rubble(rocks, dropper, walls),
        )

    @staticmethod
    def foot_rubble(rocks: Rocks, dropper: RockDropper, walls: WallFeet | None) -> Iterator[RockPlacement]:
        if rocks.foot_rubble is None:
            return iter(())
        if walls is None:
            raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_WALLS_KEY}", "missing")
        return FootRubbleLayer(rocks, rocks.foot_rubble, dropper, walls).place()

    def rocks(self) -> Rocks:
        if self._layout.rocks is None:
            raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_ROCKS_KEY}", "missing")
        return self._layout.rocks

    def heaps(self, rocks: Rocks) -> tuple[SpoilHeap, ...]:
        features = self._layout.features
        known = {} if features is None else {heap.name: heap for heap in features.spoil_heaps.heaps}
        unknown = [name for name in rocks.heap_piles.heaps if name not in known]
        if unknown:
            path = f"{LAYOUT_ROOT_NAME}.{LAYOUT_ROCKS_KEY}"
            raise LayoutFormatError(path, f"{LAYOUT_FEATURES_KEY} has no spoil heaps {unknown}")
        return tuple(known[name] for name in rocks.heap_piles.heaps)

    def on_floor(self, point: FloatArray) -> bool:
        toe = TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][1]
        return bool(self._terrain.terrace_coordinate(point[np.newaxis, :])[0] > toe)

    def ground(
        self,
        heights: FloatArray,
        roads: Sequence[SurfaceArea],
        features: Sequence[SurfaceArea],
        paths: ForestPaths,
        anchors: tuple[Anchor, ...],
    ) -> RockGround:
        rocks = self.rocks()
        reach = max(piece.size for piece in rocks.pieces) * (1.0 + rocks.scale_jitter)
        road_mask = np.zeros(heights.shape, dtype=np.bool_)
        for area in roads:
            road_mask |= area.mask
        return RockGround(
            heights,
            (
                KeepOut(road_mask, rocks.clearance, reach, self._spacing),
                KeepOut(self.areas(heights.shape, features, anchors), rocks.area_clearance, reach, self._spacing),
                KeepOut(self.trail(heights.shape, paths), rocks.clearance, reach, self._spacing),
            ),
            self._spacing,
        )

    def areas(self, shape: tuple[int, ...], features: Sequence[SurfaceArea], anchors: tuple[Anchor, ...]) -> BoolArray:
        names = {
            LAYOUT_START_PAD_KEY,
            LAYOUT_LOBE_HOLLOW_KEY + LOBE_WATER_AREA_SUFFIX,
            LAYOUT_LOBE_HOLLOW_KEY + LOBE_MUD_AREA_SUFFIX,
        }
        if self._layout.climbs is not None:
            names |= {lane.name for lane in self._layout.climbs.lanes}
        if self._layout.features is not None:
            names |= {slope.name for slope in self._layout.features.rubble_slopes}
        mask = np.zeros(shape, dtype=np.bool_)
        for area in features:
            if area.name in names:
                mask |= area.mask
        windows = GridWindows(shape, self._spacing)
        for line in (*self.area_lines(anchors), *(np.array([[a.x, a.y], [a.x, a.y]]) for a in anchors)):
            mask |= near_polyline(windows, shape, line, self._spacing)
        return mask

    def area_lines(self, anchors: tuple[Anchor, ...]) -> tuple[FloatArray, ...]:
        layout = self._layout.anchors
        if layout is None:
            raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_ANCHORS_KEY}", "missing")
        pick_up = layout.pick_up
        start = next(anchor for anchor in anchors if anchor.name == pick_up.name + ANCHOR_START_SUFFIX)
        return (
            *(np.array([point.position for point in course.points]) for course in layout.courses),
            np.array([[start.x, start.y], pick_up.exit_gate]),
        )

    def trail(self, shape: tuple[int, ...], paths: ForestPaths) -> BoolArray:
        if self._layout.forest is None:
            raise LayoutFormatError(f"{LAYOUT_ROOT_NAME}.{LAYOUT_FOREST_KEY}", "missing")
        windows = GridWindows(shape, self._spacing)
        half_width = self._layout.forest.trail.width / 2.0
        mask = near_polyline(windows, shape, paths.trail, half_width)
        for viewpoint in paths.viewpoints:
            mask |= near_polyline(windows, shape, viewpoint.spur(), half_width)
            centre = np.vstack([viewpoint.rim_point, viewpoint.rim_point])
            mask |= near_polyline(windows, shape, centre, viewpoint.viewpoint.radius)
        return mask
