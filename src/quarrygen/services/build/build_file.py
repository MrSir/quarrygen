import json
import os
from dataclasses import astuple
from typing import Any

import numpy as np

from quarrygen.constants import (
    BUILD_ANCHORS_KEY,
    BUILD_BENCHMARK_ROUTE_KEY,
    BUILD_CUT_FACES_KEY,
    BUILD_FENCES_KEY,
    BUILD_FOREST_MASK_KEY,
    BUILD_FORMAT_VERSION,
    BUILD_FORMAT_VERSION_KEY,
    BUILD_HEIGHTS_KEY,
    BUILD_NAME_KEY,
    BUILD_PIECE_KEY,
    BUILD_PITCH_DEGREES_KEY,
    BUILD_PLAYABLE_BOUNDS_KEY,
    BUILD_POINTS_KEY,
    BUILD_POSITION_KEY,
    BUILD_ROCKS_KEY,
    BUILD_ROLL_DEGREES_KEY,
    BUILD_SCALE_KEY,
    BUILD_SIZE_KEY,
    BUILD_SPACING_KEY,
    BUILD_SURFACE_INDICES_KEY,
    BUILD_SURFACE_NAMES_KEY,
    BUILD_SURFACES_KEY,
    BUILD_TOE_WALLS_KEY,
    BUILD_TRAIL_KEY,
    BUILD_YAW_DEGREES_KEY,
)
from quarrygen.services.anchors.anchor import Anchor
from quarrygen.services.build.quarry_build import FenceLine, QuarryBuild
from quarrygen.services.faces.face_placement import FacePlacement, FaceWall
from quarrygen.services.layout.quarry_layout import PlayableBounds
from quarrygen.services.rocks.rock_piles import RockPlacement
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
            BUILD_CUT_FACES_KEY: [self.cut_face(placement) for placement in build.cut_faces],
            BUILD_TOE_WALLS_KEY: [self.toe_wall(wall) for wall in build.toe_walls],
            BUILD_ROCKS_KEY: [self.rock(rock) for rock in build.rocks],
        }

    @staticmethod
    def anchor(anchor: Anchor) -> dict[str, Any]:
        return {
            BUILD_NAME_KEY: anchor.name,
            BUILD_POSITION_KEY: [anchor.x, anchor.y, anchor.z],
            BUILD_YAW_DEGREES_KEY: anchor.yaw_degrees,
        }

    @staticmethod
    def cut_face(placement: FacePlacement) -> dict[str, Any]:
        return {
            BUILD_PIECE_KEY: placement.piece,
            BUILD_POSITION_KEY: [placement.x, placement.y, placement.z],
            BUILD_YAW_DEGREES_KEY: placement.yaw_degrees,
            BUILD_PITCH_DEGREES_KEY: placement.pitch_degrees,
            BUILD_SCALE_KEY: list(placement.scale),
        }

    @staticmethod
    def toe_wall(wall: FaceWall) -> dict[str, Any]:
        return {
            BUILD_POSITION_KEY: [wall.x, wall.y, wall.z],
            BUILD_YAW_DEGREES_KEY: wall.yaw_degrees,
            BUILD_SIZE_KEY: list(wall.size),
        }

    @staticmethod
    def rock(rock: RockPlacement) -> dict[str, Any]:
        return {
            BUILD_PIECE_KEY: rock.piece,
            BUILD_POSITION_KEY: [rock.x, rock.y, rock.z],
            BUILD_YAW_DEGREES_KEY: rock.yaw_degrees,
            BUILD_PITCH_DEGREES_KEY: rock.pitch_degrees,
            BUILD_ROLL_DEGREES_KEY: rock.roll_degrees,
            BUILD_SCALE_KEY: rock.scale,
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
            tuple(self.cut_face(placement) for placement in data.get(BUILD_CUT_FACES_KEY, ())),
            tuple(self.toe_wall(wall) for wall in data.get(BUILD_TOE_WALLS_KEY, ())),
            tuple(self.rock(rock) for rock in data.get(BUILD_ROCKS_KEY, ())),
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

    @staticmethod
    def rock(data: dict[str, Any]) -> RockPlacement:
        x, y, z = (float(value) for value in data[BUILD_POSITION_KEY])
        return RockPlacement(
            data[BUILD_PIECE_KEY],
            x,
            y,
            z,
            float(data[BUILD_YAW_DEGREES_KEY]),
            float(data[BUILD_PITCH_DEGREES_KEY]),
            float(data[BUILD_ROLL_DEGREES_KEY]),
            float(data[BUILD_SCALE_KEY]),
        )

    @staticmethod
    def cut_face(values: dict[str, Any]) -> FacePlacement:
        x, y, z = values[BUILD_POSITION_KEY]
        scale_x, scale_y, scale_z = values[BUILD_SCALE_KEY]
        return FacePlacement(
            values[BUILD_PIECE_KEY],
            float(x),
            float(y),
            float(z),
            float(values[BUILD_YAW_DEGREES_KEY]),
            float(values[BUILD_PITCH_DEGREES_KEY]),
            (float(scale_x), float(scale_y), float(scale_z)),
        )

    @staticmethod
    def toe_wall(values: dict[str, Any]) -> FaceWall:
        x, y, z = values[BUILD_POSITION_KEY]
        thickness, width, height = values[BUILD_SIZE_KEY]
        return FaceWall(
            float(x),
            float(y),
            float(z),
            float(values[BUILD_YAW_DEGREES_KEY]),
            (float(thickness), float(width), float(height)),
        )

    def read_file(self, path: str | os.PathLike[str]) -> QuarryBuild:
        with open(path, encoding="utf-8") as build_file:
            return self.read(json.load(build_file))


def to_json(build: QuarryBuild, path: str | os.PathLike[str]) -> None:
    BuildWriter().write_file(build, path)


def load_build(path: str | os.PathLike[str]) -> QuarryBuild:
    return BuildReader().read_file(path)
