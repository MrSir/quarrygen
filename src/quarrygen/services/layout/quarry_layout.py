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
class QuarryLayout:
    map_size: MapSize
    outline: tuple[Point2, ...]
