import json
import math
import os
from typing import Any

from quarrygen.constants import (
    GEOMETRY_EPSILON,
    LAYOUT_EDGE_NOISE_KEY,
    LAYOUT_FEATURES_KEY,
    LAYOUT_FILE_INDENT,
    LAYOUT_FORMAT_VERSION,
    LAYOUT_FORMAT_VERSION_KEY,
    LAYOUT_HILLSIDE_KEY,
    LAYOUT_MAP_KEY,
    LAYOUT_MAP_SIZE_KEY,
    LAYOUT_MIN_FORMAT_VERSION,
    LAYOUT_OUTLINE_KEY,
    LAYOUT_OUTLINE_POINTS_KEY,
    LAYOUT_ROADS_KEY,
    LAYOUT_ROOT_NAME,
    LAYOUT_TERRACE_KEY,
    OUTLINE_MIN_POINTS,
)
from quarrygen.services.layout.edge_noise_section import EdgeNoiseReader, EdgeNoiseWriter
from quarrygen.services.layout.features_section import FeaturesReader, FeaturesWriter
from quarrygen.services.layout.hillside_section import HillsideReader, HillsideWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import (
    EdgeNoise,
    Features,
    Hillside,
    MapSize,
    Point2,
    QuarryLayout,
    Roads,
    Terrace,
)
from quarrygen.services.layout.roads_section import RoadsReader, RoadsWriter
from quarrygen.services.layout.terrace_section import TerraceReader, TerraceWriter


class LayoutReader:
    def __init__(
        self,
        terrace_reader: TerraceReader | None = None,
        hillside_reader: HillsideReader | None = None,
        edge_noise_reader: EdgeNoiseReader | None = None,
        roads_reader: RoadsReader | None = None,
        features_reader: FeaturesReader | None = None,
    ) -> None:
        self._terrace_reader = terrace_reader or TerraceReader()
        self._hillside_reader = hillside_reader or HillsideReader()
        self._edge_noise_reader = edge_noise_reader or EdgeNoiseReader()
        self._roads_reader = roads_reader or RoadsReader()
        self._features_reader = features_reader or FeaturesReader()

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
        width, depth = fields.section(LAYOUT_MAP_KEY).positive_pair(LAYOUT_MAP_SIZE_KEY)
        map_size = MapSize(width, depth)
        return QuarryLayout(
            map_size,
            self._outline(fields.section(LAYOUT_OUTLINE_KEY), map_size),
            self._terrace(fields),
            self._hillside(fields),
            self._edge_noise(fields),
            self._roads(fields),
            self._features(fields),
        )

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
    ) -> None:
        self._terrace_writer = terrace_writer or TerraceWriter()
        self._hillside_writer = hillside_writer or HillsideWriter()
        self._edge_noise_writer = edge_noise_writer or EdgeNoiseWriter()
        self._roads_writer = roads_writer or RoadsWriter()
        self._features_writer = features_writer or FeaturesWriter()

    def write(self, layout: QuarryLayout) -> dict[str, Any]:
        return {
            LAYOUT_FORMAT_VERSION_KEY: LAYOUT_FORMAT_VERSION,
            LAYOUT_MAP_KEY: {LAYOUT_MAP_SIZE_KEY: [layout.map_size.width, layout.map_size.depth]},
            LAYOUT_OUTLINE_KEY: {LAYOUT_OUTLINE_POINTS_KEY: [list(point) for point in layout.outline]},
            **self._optional_sections(layout),
        }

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
        return sections

    def write_file(self, layout: QuarryLayout, path: str | os.PathLike[str]) -> None:
        with open(path, "w", encoding="utf-8", newline="\n") as layout_file:
            json.dump(self.write(layout), layout_file, indent=LAYOUT_FILE_INDENT)
            layout_file.write("\n")


def load_layout(path: str | os.PathLike[str]) -> QuarryLayout:
    return LayoutReader().read_file(path)


def save_layout(layout: QuarryLayout, path: str | os.PathLike[str]) -> None:
    LayoutWriter().write_file(layout, path)
