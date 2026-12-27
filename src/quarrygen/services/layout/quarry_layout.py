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
class PlayableBounds:
    x_min: float
    y_min: float
    x_max: float
    y_max: float


@dataclass(frozen=True)
class WideSpot:
    angle_degrees: float
    spread_degrees: float
    extra_width: float = 0.0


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
    cut_slope: float | None = None

    def steepest_cut(self) -> float:
        return self.slope if self.cut_slope is None else self.cut_slope


@dataclass(frozen=True)
class RimRoad:
    width: float
    offset: float


@dataclass(frozen=True)
class EntranceRoad:
    width: float
    points: tuple[Point2, ...]


@dataclass(frozen=True)
class RoadDetour:
    angle_degrees: float
    spread_degrees: float
    offset: float


@dataclass(frozen=True)
class ShelfLoop:
    width: float
    offset: float = 0.0
    detours: tuple[RoadDetour, ...] = ()
    fill_slope: float | None = None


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
    ramp_taper: float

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
class RubbleSlope:
    name: str
    angle_degrees: float
    face: int
    edge_offset: float
    slope: float
    width: float
    foot_radius: float
    crest_radius: float
    bank_slope: float
    berm_height: float
    berm_width: float
    surface: str


@dataclass(frozen=True)
class Features:
    safety_berm: SafetyBerm
    lobe_hollow: LobeHollow
    scree_collapse: ScreeCollapse
    spoil_heaps: SpoilHeaps
    start_pad: StartPad
    outer_berm: OuterBerm
    rubble_slopes: tuple[RubbleSlope, ...] = ()


@dataclass(frozen=True)
class LaneFace:
    face: int
    foot_offset: float


@dataclass(frozen=True)
class ClimbLane:
    name: str
    angle_degrees: float
    faces: tuple[LaneFace, ...]
    grade: float
    width: float
    blend: float
    run_out: float
    run_in: float
    surface: str
    foot_radius: float = 0.0
    crest_radius: float = 0.0
    bank_slope: float | None = None


@dataclass(frozen=True)
class Climbs:
    lanes: tuple[ClimbLane, ...]


@dataclass(frozen=True)
class SurfaceZones:
    outside: str
    face: str
    shelf: str
    floor: str


@dataclass(frozen=True)
class Surfaces:
    names: tuple[str, ...]
    zones: SurfaceZones


@dataclass(frozen=True)
class FacePiece:
    name: str
    weight: float


@dataclass(frozen=True)
class CutFaces:
    seed: int
    straight_pieces: tuple[FacePiece, ...]
    in_corner_piece: str
    out_corner_piece: str
    piece_width: float
    piece_height: float
    overlap: float
    toe_standoff: float
    lip_standoff: float
    sink: float
    tuck: float
    bottom_setback: float
    max_hover: float
    clearance: float
    corner_threshold_degrees: float
    yaw_jitter_degrees: float
    lean_jitter_degrees: float
    scale_jitter: float
    toe_wall_height: float = 0.0
    toe_wall_standoff: float = 0.0


@dataclass(frozen=True)
class RockPiece:
    name: str
    size: float
    weight: float


@dataclass(frozen=True)
class RockRange:
    lowest: int
    highest: int


@dataclass(frozen=True)
class ToePiles:
    pieces: tuple[str, ...]
    spacing: float
    rocks: RockRange
    length: float
    standoff: float
    depth: float


@dataclass(frozen=True)
class HeapPiles:
    heaps: tuple[str, ...]
    piles: int
    rocks: RockRange
    radius: float


@dataclass(frozen=True)
class Rocks:
    seed: int
    pieces: tuple[RockPiece, ...]
    clearance: float
    area_clearance: float
    sink: float
    scale_jitter: float
    tilt_degrees: float
    toe_piles: ToePiles
    heap_piles: HeapPiles
    floor_rocks: int


@dataclass(frozen=True)
class Trail:
    width: float
    clearance: float
    points: tuple[Point2, ...]
    surface: str
    max_grade: float
    blend: float


@dataclass(frozen=True)
class Viewpoint:
    name: str
    angle_degrees: float
    radius: float
    fence_length: float
    fence_offset: float
    sign_distance: float
    sign_offset: float


@dataclass(frozen=True)
class Forest:
    road_clearance: float
    band_width: float
    trail: Trail
    viewpoints: tuple[Viewpoint, ...]


@dataclass(frozen=True)
class EntranceAnchors:
    boom_gate: float
    free_roam_start: float


@dataclass(frozen=True)
class NamedPoint:
    name: str
    position: Point2


@dataclass(frozen=True)
class Course:
    name: str
    points: tuple[NamedPoint, ...]


@dataclass(frozen=True)
class PickUp:
    name: str
    heap: str
    distance: float
    exit_gate: Point2


@dataclass(frozen=True)
class PathLeg:
    path: str
    to: Point2 | None = None
    clockwise: bool | None = None


@dataclass(frozen=True)
class AnchorLeg:
    anchors: tuple[str, ...]


@dataclass(frozen=True)
class BenchmarkRoute:
    spacing: float
    legs: tuple[PathLeg | AnchorLeg, ...]


@dataclass(frozen=True)
class Anchors:
    start_max_slope: float
    entrance: EntranceAnchors
    courses: tuple[Course, ...]
    pick_up: PickUp
    benchmark_route: BenchmarkRoute


@dataclass(frozen=True)
class BlastedWall:
    depth: float
    bed_height: float
    block_width: float
    facet_size: float


@dataclass(frozen=True)
class ScannedWall:
    maps: tuple[str, ...]
    patch_size: float


@dataclass(frozen=True)
class WallSectionSpot:
    name: str
    face: int
    index: int
    relief: str


@dataclass(frozen=True)
class QuarryWalls:
    seed: int
    section_length: float
    spacing: float
    stand_off: float
    back_depth: float
    foot_depth: float
    crest_noise: float
    crest_drop: float
    triangles: tuple[int, ...]
    collision_tolerance: float
    blasted: BlastedWall
    scanned: ScannedWall
    sections: tuple[WallSectionSpot, ...]


@dataclass(frozen=True)
class QuarryLayout:
    map_size: MapSize
    outline: tuple[Point2, ...]
    terrace: Terrace | None = None
    hillside: Hillside | None = None
    edge_noise: EdgeNoise | None = None
    roads: Roads | None = None
    features: Features | None = None
    climbs: Climbs | None = None
    surfaces: Surfaces | None = None
    forest: Forest | None = None
    anchors: Anchors | None = None
    playable_bounds: PlayableBounds | None = None
    cut_faces: CutFaces | None = None
    rocks: Rocks | None = None
    walls: QuarryWalls | None = None
