from dataclasses import dataclass


@dataclass(frozen=True)
class BlastedWall:
    bed_height: float
    block_width: float
    facet_size: float


@dataclass(frozen=True)
class SawnWall:
    step_height: float
    block_width: float


@dataclass(frozen=True)
class WeatheredWall:
    lump_size: float


@dataclass(frozen=True)
class WallZone:
    style: str
    face: int
    angle_degrees: float
    length: float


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
    crest_break: float
    crest_block: float
    clearance: float
    end_taper: float
    end_tuck: float
    triangles: tuple[int, ...]
    depth: float
    blasted: BlastedWall
    sawn: SawnWall
    weathered: WeatheredWall
    style_blend: float
    zones: tuple[WallZone, ...]
