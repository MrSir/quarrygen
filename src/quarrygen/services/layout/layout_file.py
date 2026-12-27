import json
import math
import os
from dataclasses import astuple
from typing import Any

from quarrygen.constants import (
    GEOMETRY_EPSILON,
    LAYOUT_ANCHORS_KEY,
    LAYOUT_CLIMBS_KEY,
    LAYOUT_CUT_FACES_KEY,
    LAYOUT_EDGE_NOISE_KEY,
    LAYOUT_FEATURES_KEY,
    LAYOUT_FILE_INDENT,
    LAYOUT_FOREST_KEY,
    LAYOUT_FORMAT_VERSION,
    LAYOUT_FORMAT_VERSION_KEY,
    LAYOUT_HILLSIDE_KEY,
    LAYOUT_MAP_KEY,
    LAYOUT_MAP_SIZE_KEY,
    LAYOUT_MIN_FORMAT_VERSION,
    LAYOUT_OUTLINE_KEY,
    LAYOUT_OUTLINE_POINTS_KEY,
    LAYOUT_PLAYABLE_BOUNDS_KEY,
    LAYOUT_ROADS_KEY,
    LAYOUT_ROCKS_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_SURFACES_KEY,
    LAYOUT_TERRACE_KEY,
    LAYOUT_WALLS_KEY,
    OUTLINE_MIN_POINTS,
    PLAYABLE_BOUNDS_VALUE_COUNT,
)
from quarrygen.services.layout.anchors_section import AnchorsReader, AnchorsWriter
from quarrygen.services.layout.climbs_section import ClimbsReader, ClimbsWriter
from quarrygen.services.layout.edge_noise_section import EdgeNoiseReader, EdgeNoiseWriter
from quarrygen.services.layout.faces_section import CutFacesReader, CutFacesWriter
from quarrygen.services.layout.features_section import FeaturesReader, FeaturesWriter
from quarrygen.services.layout.forest_section import ForestReader, ForestWriter
from quarrygen.services.layout.hillside_section import HillsideReader, HillsideWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    Anchors,
    Climbs,
    CutFaces,
    EdgeNoise,
    Features,
    Forest,
    Hillside,
    MapSize,
    PlayableBounds,
    Point2,
    QuarryLayout,
    QuarryWalls,
    Roads,
    Rocks,
    Surfaces,
    Terrace,
)
from quarrygen.services.layout.roads_section import RoadsReader, RoadsWriter
from quarrygen.services.layout.rocks_section import RocksReader, RocksWriter
from quarrygen.services.layout.surfaces_section import SurfacesReader, SurfacesWriter
from quarrygen.services.layout.terrace_section import TerraceReader, TerraceWriter
from quarrygen.services.layout.walls_section import WallsReader, WallsWriter


class LayoutReader:
    def __init__(
        self,
        terrace_reader: TerraceReader | None = None,
        hillside_reader: HillsideReader | None = None,
        edge_noise_reader: EdgeNoiseReader | None = None,
        roads_reader: RoadsReader | None = None,
        features_reader: FeaturesReader | None = None,
        climbs_reader: ClimbsReader | None = None,
        surfaces_reader: SurfacesReader | None = None,
        forest_reader: ForestReader | None = None,
        anchors_reader: AnchorsReader | None = None,
        cut_faces_reader: CutFacesReader | None = None,
        rocks_reader: RocksReader | None = None,
        walls_reader: WallsReader | None = None,
    ) -> None:
        self._terrace_reader = terrace_reader or TerraceReader()
        self._hillside_reader = hillside_reader or HillsideReader()
        self._edge_noise_reader = edge_noise_reader or EdgeNoiseReader()
        self._roads_reader = roads_reader or RoadsReader()
        self._features_reader = features_reader or FeaturesReader()
        self._climbs_reader = climbs_reader or ClimbsReader()
        self._surfaces_reader = surfaces_reader or SurfacesReader()
        self._forest_reader = forest_reader or ForestReader()
        self._anchors_reader = anchors_reader or AnchorsReader()
        self._cut_faces_reader = cut_faces_reader or CutFacesReader()
        self._rocks_reader = rocks_reader or RocksReader()
        self._walls_reader = walls_reader or WallsReader()

    def read_file(self, path: str | os.PathLike[str]) -> QuarryLayout:
        with open(path, encoding="utf-8") as layout_file:
            try:
                data = json.load(layout_file)
            except json.JSONDecodeError as error:
                raise LayoutFormatError(os.fspath(path), f"is not valid JSON: {error}") from error
        return self.read(data)

    def read(self, data: Any) -> QuarryLayout:
        fields = LayoutFields(data, LAYOUT_ROOT_NAME)
        self._check_version(fields)
        map_fields = fields.section(LAYOUT_MAP_KEY)
        width, depth = map_fields.positive_pair(LAYOUT_MAP_SIZE_KEY)
        map_size = MapSize(width, depth)
        return QuarryLayout(
            map_size,
            self._outline(fields.section(LAYOUT_OUTLINE_KEY), map_size),
            self._terrace(fields),
            self._hillside(fields),
            self._edge_noise(fields),
            self._roads(fields),
            self._features(fields),
            self._climbs(fields),
            self._surfaces(fields),
            self._forest(fields),
            self._anchors(fields),
            self._playable_bounds(map_fields, map_size),
            self._cut_faces(fields),
            self._rocks(fields),
            self._walls(fields),
        )

    @staticmethod
    def _playable_bounds(fields: LayoutFields, map_size: MapSize) -> PlayableBounds | None:
        if not fields.has(LAYOUT_PLAYABLE_BOUNDS_KEY):
            return None
        path = fields.child_path(LAYOUT_PLAYABLE_BOUNDS_KEY)
        bounds = PlayableBounds(*fields.numbers(LAYOUT_PLAYABLE_BOUNDS_KEY, PLAYABLE_BOUNDS_VALUE_COUNT))
        if not (bounds.x_min < bounds.x_max and bounds.y_min < bounds.y_max):
            raise LayoutFormatError(path, f"must be ordered [x_min, y_min, x_max, y_max], is {list(astuple(bounds))}")
        if not (map_size.contains((bounds.x_min, bounds.y_min)) and map_size.contains((bounds.x_max, bounds.y_max))):
            raise LayoutFormatError(path, "must lie inside the map")
        return bounds

    def _terrace(self, fields: LayoutFields) -> Terrace | None:
        if not fields.has(LAYOUT_TERRACE_KEY):
            return None
        return self._terrace_reader.read(fields.section(LAYOUT_TERRACE_KEY))

    def _hillside(self, fields: LayoutFields) -> Hillside | None:
        if not fields.has(LAYOUT_HILLSIDE_KEY):
            return None
        return self._hillside_reader.read(fields.section(LAYOUT_HILLSIDE_KEY))

    def _edge_noise(self, fields: LayoutFields) -> EdgeNoise | None:
        if not fields.has(LAYOUT_EDGE_NOISE_KEY):
            return None
        return self._edge_noise_reader.read(fields.section(LAYOUT_EDGE_NOISE_KEY))

    def _roads(self, fields: LayoutFields) -> Roads | None:
        if not fields.has(LAYOUT_ROADS_KEY):
            return None
        return self._roads_reader.read(fields.section(LAYOUT_ROADS_KEY))

    def _features(self, fields: LayoutFields) -> Features | None:
        if not fields.has(LAYOUT_FEATURES_KEY):
            return None
        return self._features_reader.read(fields.section(LAYOUT_FEATURES_KEY))

    def _climbs(self, fields: LayoutFields) -> Climbs | None:
        if not fields.has(LAYOUT_CLIMBS_KEY):
            return None
        return self._climbs_reader.read(fields.section(LAYOUT_CLIMBS_KEY))

    def _surfaces(self, fields: LayoutFields) -> Surfaces | None:
        if not fields.has(LAYOUT_SURFACES_KEY):
            return None
        return self._surfaces_reader.read(fields.section(LAYOUT_SURFACES_KEY))

    def _forest(self, fields: LayoutFields) -> Forest | None:
        if not fields.has(LAYOUT_FOREST_KEY):
            return None
        return self._forest_reader.read(fields.section(LAYOUT_FOREST_KEY))

    def _walls(self, fields: LayoutFields) -> QuarryWalls | None:
        if not fields.has(LAYOUT_WALLS_KEY):
            return None
        return self._walls_reader.read(fields.section(LAYOUT_WALLS_KEY))

    def _cut_faces(self, fields: LayoutFields) -> CutFaces | None:
        if not fields.has(LAYOUT_CUT_FACES_KEY):
            return None
        return self._cut_faces_reader.read(fields.section(LAYOUT_CUT_FACES_KEY))

    def _rocks(self, fields: LayoutFields) -> Rocks | None:
        if not fields.has(LAYOUT_ROCKS_KEY):
            return None
        return self._rocks_reader.read(fields.section(LAYOUT_ROCKS_KEY))

    def _anchors(self, fields: LayoutFields) -> Anchors | None:
        if not fields.has(LAYOUT_ANCHORS_KEY):
            return None
        return self._anchors_reader.read(fields.section(LAYOUT_ANCHORS_KEY))

    @staticmethod
    def _check_version(fields: LayoutFields) -> None:
        version = fields.integer(LAYOUT_FORMAT_VERSION_KEY)
        path = fields.child_path(LAYOUT_FORMAT_VERSION_KEY)
        if version > LAYOUT_FORMAT_VERSION:
            raise LayoutFormatError(
                path,
                f"format version {version} is newer than this quarrygen supports ({LAYOUT_FORMAT_VERSION}); "
                "update quarrygen",
            )
        if version < LAYOUT_MIN_FORMAT_VERSION:
            raise LayoutFormatError(path, f"must be at least {LAYOUT_MIN_FORMAT_VERSION}, is {version}")

    def _outline(self, fields: LayoutFields, map_size: MapSize) -> tuple[Point2, ...]:
        path = fields.child_path(LAYOUT_OUTLINE_POINTS_KEY)
        points = fields.points(LAYOUT_OUTLINE_POINTS_KEY, OUTLINE_MIN_POINTS)
        self._check_inside_map(points, map_size, path)
        self._check_distinct_neighbours(points, path)
        return points

    @staticmethod
    def _check_inside_map(points: tuple[Point2, ...], map_size: MapSize, path: str) -> None:
        for index, point in enumerate(points):
            if not map_size.contains(point):
                raise LayoutFormatError(
                    f"{path}[{index}]",
                    f"{list(point)} is outside the map (0..{map_size.width}, 0..{map_size.depth})",
                )

    @staticmethod
    def _check_distinct_neighbours(points: tuple[Point2, ...], path: str) -> None:
        for index, point in enumerate(points):
            following = points[(index + 1) % len(points)]
            if math.dist(point, following) <= GEOMETRY_EPSILON:
                raise LayoutFormatError(f"{path}[{index}]", "repeats the next point")


class LayoutWriter:
    def __init__(
        self,
        terrace_writer: TerraceWriter | None = None,
        hillside_writer: HillsideWriter | None = None,
        edge_noise_writer: EdgeNoiseWriter | None = None,
        roads_writer: RoadsWriter | None = None,
        features_writer: FeaturesWriter | None = None,
        climbs_writer: ClimbsWriter | None = None,
        surfaces_writer: SurfacesWriter | None = None,
        forest_writer: ForestWriter | None = None,
        anchors_writer: AnchorsWriter | None = None,
        cut_faces_writer: CutFacesWriter | None = None,
        rocks_writer: RocksWriter | None = None,
        walls_writer: WallsWriter | None = None,
    ) -> None:
        self._terrace_writer = terrace_writer or TerraceWriter()
        self._hillside_writer = hillside_writer or HillsideWriter()
        self._edge_noise_writer = edge_noise_writer or EdgeNoiseWriter()
        self._roads_writer = roads_writer or RoadsWriter()
        self._features_writer = features_writer or FeaturesWriter()
        self._climbs_writer = climbs_writer or ClimbsWriter()
        self._surfaces_writer = surfaces_writer or SurfacesWriter()
        self._forest_writer = forest_writer or ForestWriter()
        self._anchors_writer = anchors_writer or AnchorsWriter()
        self._cut_faces_writer = cut_faces_writer or CutFacesWriter()
        self._rocks_writer = rocks_writer or RocksWriter()
        self._walls_writer = walls_writer or WallsWriter()

    def write(self, layout: QuarryLayout) -> dict[str, Any]:
        return {
            LAYOUT_FORMAT_VERSION_KEY: LAYOUT_FORMAT_VERSION,
            LAYOUT_MAP_KEY: self._map(layout),
            LAYOUT_OUTLINE_KEY: {LAYOUT_OUTLINE_POINTS_KEY: [list(point) for point in layout.outline]},
            **self._optional_sections(layout),
        }

    @staticmethod
    def _map(layout: QuarryLayout) -> dict[str, Any]:
        section: dict[str, Any] = {LAYOUT_MAP_SIZE_KEY: [layout.map_size.width, layout.map_size.depth]}
        if layout.playable_bounds is not None:
            section[LAYOUT_PLAYABLE_BOUNDS_KEY] = list(astuple(layout.playable_bounds))
        return section

    def _optional_sections(self, layout: QuarryLayout) -> dict[str, Any]:
        sections: dict[str, Any] = {}
        if layout.terrace is not None:
            sections[LAYOUT_TERRACE_KEY] = self._terrace_writer.write(layout.terrace)
        if layout.hillside is not None:
            sections[LAYOUT_HILLSIDE_KEY] = self._hillside_writer.write(layout.hillside)
        if layout.edge_noise is not None:
            sections[LAYOUT_EDGE_NOISE_KEY] = self._edge_noise_writer.write(layout.edge_noise)
        if layout.roads is not None:
            sections[LAYOUT_ROADS_KEY] = self._roads_writer.write(layout.roads)
        if layout.features is not None:
            sections[LAYOUT_FEATURES_KEY] = self._features_writer.write(layout.features)
        if layout.climbs is not None:
            sections[LAYOUT_CLIMBS_KEY] = self._climbs_writer.write(layout.climbs)
        if layout.surfaces is not None:
            sections[LAYOUT_SURFACES_KEY] = self._surfaces_writer.write(layout.surfaces)
        if layout.forest is not None:
            sections[LAYOUT_FOREST_KEY] = self._forest_writer.write(layout.forest)
        if layout.anchors is not None:
            sections[LAYOUT_ANCHORS_KEY] = self._anchors_writer.write(layout.anchors)
        if layout.walls is not None:
            sections[LAYOUT_WALLS_KEY] = self._walls_writer.write(layout.walls)
        if layout.cut_faces is not None:
            sections[LAYOUT_CUT_FACES_KEY] = self._cut_faces_writer.write(layout.cut_faces)
        if layout.rocks is not None:
            sections[LAYOUT_ROCKS_KEY] = self._rocks_writer.write(layout.rocks)
        return sections

    def write_file(self, layout: QuarryLayout, path: str | os.PathLike[str]) -> None:
        with open(path, "w", encoding="utf-8", newline="\n") as layout_file:
            json.dump(self.write(layout), layout_file, indent=LAYOUT_FILE_INDENT)
            layout_file.write("\n")


def load_layout(path: str | os.PathLike[str]) -> QuarryLayout:
    return LayoutReader().read_file(path)


def save_layout(layout: QuarryLayout, path: str | os.PathLike[str]) -> None:
    LayoutWriter().write_file(layout, path)
