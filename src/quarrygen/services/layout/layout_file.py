import json
import math
import os
from typing import Any

from quarrygen.constants import (
    GEOMETRY_EPSILON,
    LAYOUT_FILE_INDENT,
    LAYOUT_FORMAT_VERSION,
    LAYOUT_FORMAT_VERSION_KEY,
    LAYOUT_MAP_KEY,
    LAYOUT_MAP_SIZE_KEY,
    LAYOUT_MIN_FORMAT_VERSION,
    LAYOUT_OUTLINE_KEY,
    LAYOUT_OUTLINE_POINTS_KEY,
    LAYOUT_ROOT_NAME,
    OUTLINE_MIN_POINTS,
)
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import MapSize, Point2, QuarryLayout


class LayoutReader:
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
        return QuarryLayout(map_size, self._outline(fields.section(LAYOUT_OUTLINE_KEY), map_size))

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
    def write(self, layout: QuarryLayout) -> dict[str, Any]:
        return {
            LAYOUT_FORMAT_VERSION_KEY: LAYOUT_FORMAT_VERSION,
            LAYOUT_MAP_KEY: {LAYOUT_MAP_SIZE_KEY: [layout.map_size.width, layout.map_size.depth]},
            LAYOUT_OUTLINE_KEY: {LAYOUT_OUTLINE_POINTS_KEY: [list(point) for point in layout.outline]},
        }

    def write_file(self, layout: QuarryLayout, path: str | os.PathLike[str]) -> None:
        with open(path, "w", encoding="utf-8", newline="\n") as layout_file:
            json.dump(self.write(layout), layout_file, indent=LAYOUT_FILE_INDENT)
            layout_file.write("\n")


def load_layout(path: str | os.PathLike[str]) -> QuarryLayout:
    return LayoutReader().read_file(path)


def save_layout(layout: QuarryLayout, path: str | os.PathLike[str]) -> None:
    LayoutWriter().write_file(layout, path)
