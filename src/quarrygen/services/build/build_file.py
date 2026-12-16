import json
import os
from dataclasses import astuple
from typing import Any

import numpy as np

from quarrygen.constants import (
    BUILD_ANCHORS_KEY,
    BUILD_BENCHMARK_ROUTE_KEY,
    BUILD_FENCES_KEY,
    BUILD_FOREST_MASK_KEY,
    BUILD_FORMAT_VERSION,
    BUILD_FORMAT_VERSION_KEY,
    BUILD_HEIGHTS_KEY,
    BUILD_NAME_KEY,
    BUILD_PLAYABLE_BOUNDS_KEY,
    BUILD_POINTS_KEY,
    BUILD_POSITION_KEY,
    BUILD_SPACING_KEY,
    BUILD_SURFACE_INDICES_KEY,
    BUILD_SURFACE_NAMES_KEY,
    BUILD_SURFACES_KEY,
    BUILD_TRAIL_KEY,
    BUILD_YAW_DEGREES_KEY,
)
from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.build.quarry_build import FenceLine, QuarryBuild
from quarrygen.services.layout.quarry_layout import PlayableBounds
from quarrygen.services.surfaces.surface_map import SurfaceGrid


class BuildWriter:
    def write(self, build: QuarryBuild) -> dict[str, Any]:
        return {
            BUILD_FORMAT_VERSION_KEY: BUILD_FORMAT_VERSION,
            BUILD_SPACING_KEY: build.spacing,
            BUILD_HEIGHTS_KEY: build.heights.tolist(),
            BUILD_SURFACES_KEY: {
                BUILD_SURFACE_NAMES_KEY: list(build.surfaces.names),
                BUILD_SURFACE_INDICES_KEY: build.surfaces.indices.tolist(),
            },
            BUILD_FOREST_MASK_KEY: build.forest_mask.tolist(),
            BUILD_PLAYABLE_BOUNDS_KEY: list(astuple(build.playable_bounds)),
            BUILD_ANCHORS_KEY: [self.anchor(anchor) for anchor in build.anchors],
            BUILD_BENCHMARK_ROUTE_KEY: [self.anchor(anchor) for anchor in build.benchmark_route],
            BUILD_TRAIL_KEY: build.trail.tolist(),
            BUILD_FENCES_KEY: [
                {BUILD_NAME_KEY: fence.name, BUILD_POINTS_KEY: fence.points.tolist()} for fence in build.fences
            ],
        }

    @staticmethod
    def anchor(anchor: Anchor) -> dict[str, Any]:
        return {
            BUILD_NAME_KEY: anchor.name,
            BUILD_POSITION_KEY: [anchor.x, anchor.y, anchor.z],
            BUILD_YAW_DEGREES_KEY: anchor.yaw_degrees,
        }

    def write_file(self, build: QuarryBuild, path: str | os.PathLike[str]) -> None:
        with open(path, "w", encoding="utf-8", newline="\n") as build_file:
            json.dump(self.write(build), build_file)
            build_file.write("\n")


class BuildReader:
    def read(self, data: dict[str, Any]) -> QuarryBuild:
        self.check_version(data)
        surfaces = data[BUILD_SURFACES_KEY]
        return QuarryBuild(
            float(data[BUILD_SPACING_KEY]),
            np.array(data[BUILD_HEIGHTS_KEY], dtype=np.float64),
            SurfaceGrid(
                tuple(surfaces[BUILD_SURFACE_NAMES_KEY]),
                np.array(surfaces[BUILD_SURFACE_INDICES_KEY], dtype=np.uint8),
            ),
            np.array(data[BUILD_FOREST_MASK_KEY], dtype=np.uint8),
            PlayableBounds(*(float(value) for value in data[BUILD_PLAYABLE_BOUNDS_KEY])),
            tuple(self.anchor(anchor) for anchor in data[BUILD_ANCHORS_KEY]),
            tuple(self.anchor(anchor) for anchor in data[BUILD_BENCHMARK_ROUTE_KEY]),
            np.array(data[BUILD_TRAIL_KEY], dtype=np.float64),
            tuple(
                FenceLine(fence[BUILD_NAME_KEY], np.array(fence[BUILD_POINTS_KEY], dtype=np.float64))
                for fence in data[BUILD_FENCES_KEY]
            ),
        )

    @staticmethod
    def check_version(data: dict[str, Any]) -> None:
        version = data[BUILD_FORMAT_VERSION_KEY]
        if version > BUILD_FORMAT_VERSION:
            raise ValueError(
                f"{BUILD_FORMAT_VERSION_KEY}: {version} is newer than this quarrygen supports ({BUILD_FORMAT_VERSION})"
            )

    @staticmethod
    def anchor(values: dict[str, Any]) -> Anchor:
        x, y, z = values[BUILD_POSITION_KEY]
        return Anchor(values[BUILD_NAME_KEY], float(x), float(y), float(z), float(values[BUILD_YAW_DEGREES_KEY]))

    def read_file(self, path: str | os.PathLike[str]) -> QuarryBuild:
        with open(path, encoding="utf-8") as build_file:
            return self.read(json.load(build_file))


def to_json(build: QuarryBuild, path: str | os.PathLike[str]) -> None:
    BuildWriter().write_file(build, path)


def load_build(path: str | os.PathLike[str]) -> QuarryBuild:
    return BuildReader().read_file(path)
