from dataclasses import dataclass
from typing import TypeAlias

Point2: TypeAlias = tuple[float, float]


@dataclass(frozen=True)
class MapSize:
    width: float
    depth: float

    def contains(self, point: Point2) -> bool:
        return 0.0 <= point[0] <= self.width and 0.0 <= point[1] <= self.depth


@dataclass(frozen=True)
class WideSpot:
    angle_degrees: float
    spread_degrees: float


@dataclass(frozen=True)
class ShelfWidth:
    min_width: float
    max_width: float
    wide_spots: tuple[WideSpot, ...]


@dataclass(frozen=True)
class Terrace:
    floor_height: float
    bench_heights: tuple[float, float]
    face_slope: float
    face_rounding: float
    shelf_width: ShelfWidth


@dataclass(frozen=True)
class Hillside:
    grade: float
    uphill_direction: Point2

    @classmethod
    def flat(cls) -> "Hillside":
        return cls(0.0, (0.0, 1.0))


@dataclass(frozen=True)
class NoiseLayer:
    seed: int
    amplitude: float
    wavelength: float

    @classmethod
    def silent(cls) -> "NoiseLayer":
        return cls(0, 0.0, 1.0)


@dataclass(frozen=True)
class EdgeNoise:
    distance: NoiseLayer
    face: NoiseLayer

    @classmethod
    def silent(cls) -> "EdgeNoise":
        return cls(NoiseLayer.silent(), NoiseLayer.silent())


@dataclass(frozen=True)
class QuarryLayout:
    map_size: MapSize
    outline: tuple[Point2, ...]
    terrace: Terrace | None = None
    hillside: Hillside | None = None
    edge_noise: EdgeNoise | None = None
