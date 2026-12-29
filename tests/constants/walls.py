from typing import Any

WALL_DATA: dict[str, Any] = {
    "seed": 7,
    "section_length": 30.0,
    "spacing": 0.5,
    "stand_off": 0.3,
    "back_depth": 2.5,
    "foot_depth": 1.0,
    "crest_noise": 0.2,
    "crest_drop": 0.8,
    "crest_break": 0.7,
    "crest_block": 2.0,
    "clearance": 1.0,
    "end_taper": 6.0,
    "end_tuck": 1.0,
    "triangles": [6000, 2000, 800, 250],
    "depth": 1.0,
    "blasted": {"bed_height": 1.5, "block_width": 1.9, "facet_size": 4.5},
    "sawn": {"step_height": 3.0, "block_width": 6.0},
    "weathered": {"lump_size": 4.0},
    "style_blend": 36.0,
    "style_zones": [
        {"style": "sawn", "face": "lower", "angle_degrees": 0.0, "length": 60.0},
        {"style": "weathered", "face": "lower", "angle_degrees": 180.0, "length": 40.0},
    ],
}
WALLS_PATH = "layout.walls"

WALL_CIRCLE_RADIUS = 90.0
WALL_CIRCLE_RISE = 12.0
WALL_CIRCLE_LEAN = 0.25
WALL_DEGENERATE_AREA = 1e-9
WALL_SEAM_TOLERANCE = 1e-9
WALL_TIGHT_RADIUS = 1.5
WALL_SEEDS = (-(2**63), -5, 0, 1, 2**40)
WALL_FACE_ANGLES = (60.0, 76.0, 90.0)
WALL_FACE_HEIGHTS = (1.0, 2.0, 12.0, 40.0)
WALL_SECTION_LENGTHS = (6.0, 10.0, 30.0, 60.0)
WALL_SPACINGS = (0.25, 0.5, 2.0)
WALL_RANDOM_SEEDS = 40
WALL_LOW_RISE = 2.0
WALL_LOW_END_VALUES: tuple[dict[str, float], ...] = (
    {"end_tuck": 2.4},
    {"end_tuck": 2.2, "foot_depth": 0.1, "crest_drop": 0.5},
    {"foot_depth": 0.0, "crest_drop": 1.0},
    {"foot_depth": 0.0, "end_tuck": 2.4, "crest_drop": 0.0},
)
WALL_LEAST_BODY_CHANGES = {"foot_depth": 0.0, "end_tuck": 1.0}
WALL_LEAST_BODY_CREST_DROPS = (0.89, 0.91)
WALL_LEAST_BROKEN_BODY = {"foot_depth": 0.0, "end_tuck": 0.0, "crest_noise": 0.0, "crest_drop": 1.0}
WALL_LEAST_BROKEN_BODY_BREAKS = (0.89, 0.91)
WALL_ACCEPTED_TUCKS = ((2.5, 2.4), (10.0, 9.8), (0.2, 0.0))
WALL_THIN_TUCKS = ((2.5, 2.4999999), (2.5, 2.41), (10.0, 9.95), (0.1, 0.01))
WALL_CREST_LIMIT = 0.02
WALL_CREST_OVERLAP = 0.01
WALL_CREST_RUN = (0.0, 560.0)
WALL_CREST_LENGTH = 20.0
WALL_CREST_SEEDS = 20
WALL_BACK_SPACINGS = (1.0, 2.0, 4.0, 8.0)
WALL_GAME_SPACING = 0.125
WALL_GAME_TRIANGLES = [15000, 4000, 1000, 250]
WALL_GAME_LEAN = 1.0 / 4.6
WALL_CREST_STEPS: tuple[tuple[float, float, dict[str, float]], ...] = (
    (4.0, 182.5, {"crest_drop": 0.3}),
    (4.0, 182.5, {}),
    (12.0, 327.25, {}),
    (40.0, 98.75, {}),
    (12.0, 327.25, {"crest_drop": 1.0}),
    (12.0, 327.25, {"crest_noise": 0.0}),
    (4.0, 53.0, {"depth": 3.0}),
    (12.0, 327.25, {"crest_break": 0.0}),
    (12.0, 327.25, {"crest_break": 1.0}),
    (12.0, 327.25, {"crest_break": 1.0, "crest_block": 0.2}),
    (4.0, 182.5, {"crest_break": 1.0, "crest_block": 30.0}),
    (4.0, 182.5, {"crest_break": 1.0, "crest_drop": 0.0}),
)
WALL_EDGE_VALUES: tuple[dict[str, float], ...] = (
    {"stand_off": 0.0},
    {"stand_off": 3.0},
    {"depth": 0.01},
    {"depth": 3.0},
    {"foot_depth": 0.0},
    {"foot_depth": 10.0},
    {"crest_noise": 0.0},
    {"crest_noise": 1.0},
    {"crest_drop": 0.0},
    {"crest_drop": 1.0},
    {"crest_break": 0.0},
    {"crest_break": 1.0},
    {"crest_block": 0.2},
    {"crest_block": 30.0},
    {"crest_break": 1.0, "crest_block": 0.2, "crest_drop": 0.0},
    {"crest_break": 1.0, "crest_noise": 1.0, "depth": 3.0},
    {"end_taper": 0.0},
    {"end_taper": 60.0},
    {"end_tuck": 0.0},
    {"end_tuck": 2.4},
    {"style_blend": 0.1},
)
WALL_NUMBER_LIMITS = (
    ("section_length", 10.0, 60.0),
    ("spacing", 0.1, 2.0),
    ("stand_off", 0.0, 10.0),
    ("back_depth", 1.1, 10.0),
    ("foot_depth", 0.0, 10.0),
    ("crest_noise", 0.0, 1.0),
    ("crest_drop", 0.0, 1.0),
    ("crest_break", 0.0, 1.0),
    ("crest_block", 0.2, 30.0),
    ("clearance", 0.0, 10.0),
    ("end_taper", 0.0, 60.0),
    ("style_blend", 0.1, 60.0),
)
WALL_FEATURE_SIZES = (
    ("blasted", "bed_height"),
    ("blasted", "block_width"),
    ("blasted", "facet_size"),
    ("sawn", "step_height"),
    ("sawn", "block_width"),
    ("weathered", "lump_size"),
)
WALL_LIMIT_STEP = 0.01

CREST_LOOP = 600.0
CREST_STATION_COUNT = 60001
CREST_SEEDS = 20
CREST_BLOCKS = (0.2, 2.0, 30.0, 5000.0)
CREST_BREAK = 0.7
CREST_BLOCK = 2.0
CREST_CHIP_SHARE = 0.3
CREST_WHOLE_SHARE = (0.25, 0.65)
CREST_MEAN_BLOCK = (1.4, 4.0)
CREST_LEVEL_COLUMNS = 3

RELIEF_LOOP = 100.0
RELIEF_STATION_COUNT = 401
RELIEF_HEIGHT_COUNT = 41
RELIEF_MAX_HEIGHT = 20.0
RELIEF_TOLERANCE = 1e-9
RELIEF_SEEDS = 20
CELL_SIZE = 2.0
CELL_JITTER = 0.7
CELL_ROWS = 6

GRID_BLOCK = 8
GRID_CELLS = (16, 24)
GRID_SEEDS = 30
CAP_SEEDS = 50
CAP_POINT_LIMIT = 12
CAP_FLAT_AREA = 1e-6

BENCHED_FACE_SLOPE = 4.0
BENCHED_FACE_ROUNDING = 0.8
BENCHED_SECTION_LENGTH = 40.0
BENCHED_RAMP_CLEARANCE = 0.8
BENCHED_RAMP_REACH = 20.0
