import copy
import dataclasses
import math
from collections.abc import Sequence
from typing import Any
from unittest.mock import MagicMock

import numpy as np

from quarrygen.constants import LOWER_FACE_INDEX, TERRACE_FACE_COORDINATES
from quarrygen.services.features.rock_garden import RockGardenFeature
from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import BoulderFill, BoulderPiece, QuarryLayout, RockGarden
from quarrygen.services.roads.road_carver import GridWindows
from quarrygen.services.rocks.boulder_pile import BoulderPile
from quarrygen.services.rocks.rock_garden_fill import RockGardenFill
from quarrygen.services.rocks.rock_piles import RockPlacement
from tests.constants.boulders import (
    BOULDER_DATA,
    BOULDER_GARDEN_ANGLE,
    BOULDER_GARDEN_CENTRE,
    BOULDER_GROUND_GRADE,
    BOULDER_GROUND_LEVEL,
    BOULDER_GROUND_SHAPE,
    BOULDER_PILE_SHAPE,
    BOULDER_TOLERANCE,
    WHEEL_CHECK_FINE_ROWS,
    WHEEL_CHECK_FINE_STEP,
    WHEEL_CHECK_HALF_WIDTH,
    WHEEL_CHECK_HEADINGS,
    WHEEL_CHECK_RADIUS,
    WHEEL_CHECK_RIM,
    WHEEL_CHECK_SPACING,
)


def boulder_data(**overrides: Any) -> dict[str, Any]:
    return copy.deepcopy({**BOULDER_DATA, **overrides})


def piece_from(data: dict[str, Any]) -> BoulderPiece:
    length, width, height = data["half_extents"]
    return BoulderPiece(data["name"], (length, width, height), data["weight"])


def boulder_fill(**overrides: Any) -> BoulderFill:
    data = boulder_data(**overrides)
    smallest, largest = data["size"]
    lowest, highest = data["top"]
    return BoulderFill(
        data["seed"],
        tuple(piece_from(piece) for piece in data["pieces"]),
        (smallest, largest),
        (lowest, highest),
        data["overlap"],
        data["max_count"],
    )


def boulder_piece(length: float, width: float, height: float) -> BoulderPiece:
    return BoulderPiece("Ball", (length, width, height), 1.0)


def flat_pile(level: float = 0.0) -> BoulderPile:
    return BoulderPile(
        np.full(BOULDER_PILE_SHAPE, level), np.ones(BOULDER_PILE_SHAPE, dtype=np.bool_), WHEEL_CHECK_SPACING
    )


def boulder_garden(**overrides: Any) -> RockGarden:
    ditch = RockGarden(BOULDER_GARDEN_CENTRE, 20.0, 10.0, BOULDER_GARDEN_ANGLE, 0.5, 2.0, "Rock")
    return dataclasses.replace(ditch, **overrides)


def with_rock_garden(layout: QuarryLayout, garden: RockGarden | None) -> QuarryLayout:
    assert layout.features is not None
    return dataclasses.replace(layout, features=dataclasses.replace(layout.features, rock_garden=garden))


def small_garden(**overrides: Any) -> RockGarden:
    return boulder_garden(**{"length": 6.0, "width": 6.0, "side_width": 1.0, **overrides})


@dataclasses.dataclass(frozen=True, eq=False)
class Ditch:
    garden: RockGarden
    heights: FloatArray
    level: float

    def place(self, fill: BoulderFill) -> tuple[RockPlacement, ...]:
        return RockGardenFill(self.garden, fill, self.heights, self.level, 1.0).place()

    def axes(self) -> FloatArray:
        turn = math.radians(self.garden.angle_degrees)
        return np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])

    def half_size(self) -> FloatArray:
        return np.array([self.garden.length, self.garden.width]) / 2.0

    def to_map(self, local: FloatArray) -> FloatArray:
        return np.asarray(np.array(self.garden.centre) + local @ self.axes(), dtype=np.float64)

    def insets(self, points: FloatArray) -> FloatArray:
        local = (points - np.array(self.garden.centre)) @ self.axes().T
        return np.asarray((self.half_size() - np.abs(local)).min(axis=-1), dtype=np.float64)

    def dirt(self, points: FloatArray) -> FloatArray:
        return GridSampler(self.heights).sample(points)


def dug_ditch(garden: RockGarden) -> Ditch:
    rows, columns = BOULDER_GROUND_SHAPE
    ground = BOULDER_GROUND_LEVEL + vertex_grid(columns - 1.0, rows - 1.0, 1.0) @ np.array(BOULDER_GROUND_GRADE)
    terrain = MagicMock()
    terrain.terrace_coordinate.side_effect = lambda points: np.full(
        points.shape[:-1], TERRACE_FACE_COORDINATES[LOWER_FACE_INDEX][1] + 1.0
    )
    result = RockGardenFeature(garden, terrain, GridWindows(BOULDER_GROUND_SHAPE, 1.0), 1.0).apply(ground)
    assert result.garden_level is not None
    return Ditch(garden, result.heights, result.garden_level)


class PlacedBoulders:
    def __init__(self, placed: Sequence[RockPlacement], fill: BoulderFill) -> None:
        extents = {piece.name: piece.half_extents for piece in fill.pieces}
        self.half_extents = np.array([extents[rock.piece] for rock in placed]) * np.array([
            [rock.scale] for rock in placed
        ])
        self.points = np.array([(rock.x, rock.y) for rock in placed])
        self.tops = np.array([rock.z for rock in placed]) + 2.0 * self.half_extents[:, 2]
        self.sizes = 2.0 * self.half_extents.max(axis=1)
        self._yaws = np.radians([rock.yaw_degrees for rock in placed])

    def raise_surface(self, surface: FloatArray, points: FloatArray, numbers: Sequence[int]) -> None:
        for number in numbers:
            length, width, height = self.half_extents[number]
            away = points - self.points[number]
            cosine, sine = math.cos(self._yaws[number]), math.sin(self._yaws[number])
            along = (away[..., 0] * cosine + away[..., 1] * sine) / length
            across = (away[..., 1] * cosine - away[..., 0] * sine) / width
            shares = 1.0 - along**2 - across**2
            crown = self.tops[number] - height + height * np.sqrt(np.maximum(shares, 0.0))
            np.maximum(surface, np.where(shares > 0.0, crown, -np.inf), out=surface)

    def near(self, point: FloatArray, reach: float) -> list[int]:
        away = np.linalg.norm(self.points - point, axis=1)
        return [int(number) for number in np.flatnonzero(away <= reach + self.sizes / 2.0)]


def wheel_gaps(ditch: Ditch, boulders: PlacedBoulders, stride: int) -> int:
    reach = math.ceil(WHEEL_CHECK_RADIUS / WHEEL_CHECK_SPACING)
    along, across = (
        np.arange(-count, count + 1) * WHEEL_CHECK_SPACING
        for count in np.ceil(ditch.half_size() / WHEEL_CHECK_SPACING).astype(int) + reach
    )
    local = np.stack(np.meshgrid(along, across), axis=-1)
    points = ditch.to_map(local)
    dirt = ditch.dirt(points)
    rocks = np.full(dirt.shape, -np.inf)
    centres = (boulders.points - np.array(ditch.garden.centre)) @ ditch.axes().T
    for number, (x, y) in enumerate(centres):
        half = boulders.sizes[number] / 2.0 + WHEEL_CHECK_SPACING
        window = (
            slice(*np.searchsorted(across, [y - half, y + half])),
            slice(*np.searchsorted(along, [x - half, x + half])),
        )
        boulders.raise_surface(rocks[window], points[window], [number])
    probed = (ditch.half_size() - np.abs(local)).min(axis=-1) > WHEEL_CHECK_RIM + BOULDER_TOLERANCE
    gaps = np.zeros(dirt.shape, dtype=np.bool_)
    for heading in range(WHEEL_CHECK_HEADINGS):
        gaps |= wheel_drop(dirt, heading, reach) > wheel_drop(rocks, heading, reach)
    middle_row, middle_column = (len(across) - 1) // 2, (len(along) - 1) // 2
    return int(np.count_nonzero((gaps & probed)[middle_row % stride :: stride, middle_column % stride :: stride]))


def wheel_drop(surface: FloatArray, heading: int, reach: int) -> FloatArray:
    turn = heading * math.pi / WHEEL_CHECK_HEADINGS
    rows, columns = surface.shape
    padded = np.pad(surface, reach, constant_values=-np.inf)
    contact = np.full(surface.shape, -np.inf)
    for row in range(-reach, reach + 1):
        for column in range(-reach, reach + 1):
            forward = (column * math.cos(turn) + row * math.sin(turn)) * WHEEL_CHECK_SPACING
            sideways = (row * math.cos(turn) - column * math.sin(turn)) * WHEEL_CHECK_SPACING
            if abs(forward) > WHEEL_CHECK_RADIUS or abs(sideways) > WHEEL_CHECK_HALF_WIDTH + BOULDER_TOLERANCE:
                continue
            lift = math.sqrt(WHEEL_CHECK_RADIUS**2 - forward**2) - WHEEL_CHECK_RADIUS
            moved = padded[reach + row : reach + row + rows, reach + column : reach + column + columns]
            np.maximum(contact, moved + lift, out=contact)
    return contact


def fine_wheel_gaps(ditch: Ditch, boulders: PlacedBoulders, points: FloatArray) -> list[tuple[float, float, int]]:
    half_count = math.floor(WHEEL_CHECK_RADIUS / WHEEL_CHECK_FINE_STEP)
    forward = np.arange(-half_count, half_count + 1) * WHEEL_CHECK_FINE_STEP
    sideways = np.linspace(-WHEEL_CHECK_HALF_WIDTH, WHEEL_CHECK_HALF_WIDTH, WHEEL_CHECK_FINE_ROWS)
    tread = np.stack(np.meshgrid(forward, sideways), axis=-1)
    lifts = np.sqrt(WHEEL_CHECK_RADIUS**2 - tread[..., 0] ** 2) - WHEEL_CHECK_RADIUS
    turns = np.arange(WHEEL_CHECK_HEADINGS) * math.pi / WHEEL_CHECK_HEADINGS
    turned = np.stack([
        tread @ np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]]) for turn in turns
    ])
    gaps = []
    for point in points:
        touched = point + turned @ ditch.axes()
        rocks = np.full(touched.shape[:-1], -np.inf)
        boulders.raise_surface(rocks, touched, boulders.near(point, WHEEL_CHECK_RADIUS + WHEEL_CHECK_HALF_WIDTH))
        open_headings = (ditch.dirt(touched) + lifts).max(axis=(1, 2)) > (rocks + lifts).max(axis=(1, 2))
        gaps += [(float(point[0]), float(point[1]), int(heading)) for heading in np.flatnonzero(open_headings)]
    return gaps


def random_wheel_points(ditch: Ditch, count: int, seed: int) -> FloatArray:
    limits = ditch.half_size() - WHEEL_CHECK_RIM
    return ditch.to_map(np.random.default_rng(seed).uniform(-limits, limits, (count, 2)))


def covered_share(ditch: Ditch, boulders: PlacedBoulders, count: int, seed: int) -> float:
    points = ditch.to_map(np.random.default_rng(seed).uniform(-ditch.half_size(), ditch.half_size(), (count, 2)))
    rocks = np.full(count, -np.inf)
    boulders.raise_surface(rocks, points, range(len(boulders.points)))
    return float(np.mean(rocks > ditch.dirt(points)))
