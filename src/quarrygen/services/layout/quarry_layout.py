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
class RoadSurfaces:
    road: str
    ramp: str


@dataclass(frozen=True)
class Shoulder:
    width: float
    slope: float


@dataclass(frozen=True)
class RimRoad:
    width: float
    offset: float


@dataclass(frozen=True)
class EntranceRoad:
    width: float
    points: tuple[Point2, ...]


@dataclass(frozen=True)
class ShelfLoop:
    width: float


@dataclass(frozen=True)
class Ramp:
    width: float
    grade: float
    start_angle_degrees: float
    clockwise: bool
    face_offset: float


@dataclass(frozen=True)
class Roads:
    surfaces: RoadSurfaces
    crossfall: float
    shoulder: Shoulder
    smoothing_length: float
    link_length: float
    rim_road: RimRoad
    entrance_road: EntranceRoad
    shelf_loop: ShelfLoop
    entrance_ramp: Ramp
    floor_ramp: Ramp


@dataclass(frozen=True)
class SafetyBerm:
    height: float
    width: float
    max_slope: float
    rim_offset: float
    lip_offset: float
    gap_taper: float
    surface: str

    def edge_offset(self, face: int) -> float:
        return (self.rim_offset, self.lip_offset)[face]


@dataclass(frozen=True)
class LobeHollow:
    centre: Point2
    radius: float
    depth: float
    water_radius: float
    mud_width: float
    water_surface: str
    mud_surface: str


@dataclass(frozen=True)
class ScreeCollapse:
    angle_degrees: float
    face: int
    top_width: float
    slope: float
    fan_spread: float
    blend: float
    surface: str


@dataclass(frozen=True)
class LongSide:
    angle_degrees: float
    spread_degrees: float
    slope: float


@dataclass(frozen=True)
class SpoilHeap:
    name: str
    centre: Point2
    height: float
    top_radius: float
    slope: float
    long_side: LongSide | None = None


@dataclass(frozen=True)
class SpoilHeaps:
    surface: str
    rounding: float
    heaps: tuple[SpoilHeap, ...]


@dataclass(frozen=True)
class StartPad:
    centre: Point2
    radius: float
    blend: float
    surface: str


@dataclass(frozen=True)
class OuterBerm:
    width: float
    curve_length: float
    slope: float
    gap_taper: float
    surface: str


@dataclass(frozen=True)
class Features:
    safety_berm: SafetyBerm
    lobe_hollow: LobeHollow
    scree_collapse: ScreeCollapse
    spoil_heaps: SpoilHeaps
    start_pad: StartPad
    outer_berm: OuterBerm


@dataclass(frozen=True)
class QuarryLayout:
    map_size: MapSize
    outline: tuple[Point2, ...]
    terrace: Terrace | None = None
    hillside: Hillside | None = None
    edge_noise: EdgeNoise | None = None
    roads: Roads | None = None
    features: Features | None = None
