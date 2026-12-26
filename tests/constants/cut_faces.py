from typing import Any

from quarrygen.services.layout.quarry_layout import FacePiece

CUT_FACE_VALUES: dict[str, Any] = {
    "seed": 3,
    "straight_pieces": (FacePiece("FaceA", 1.0), FacePiece("FaceB", 1.0)),
    "in_corner_piece": "FaceIn",
    "out_corner_piece": "FaceOut",
    "piece_width": 10.0,
    "piece_height": 10.0,
    "overlap": 1.0,
    "toe_standoff": 0.5,
    "lip_standoff": 0.0,
    "sink": 0.0,
    "tuck": 0.5,
    "bottom_setback": 1.0,
    "max_hover": 2.5,
    "clearance": 1.0,
    "corner_threshold_degrees": 45.0,
    "yaw_jitter_degrees": 0.0,
    "lean_jitter_degrees": 0.0,
    "scale_jitter": 0.0,
}
CUT_FACE_WALL_VALUES: dict[str, Any] = {"toe_wall_height": 1.5, "toe_wall_standoff": 0.5}
CUT_FACE_CIRCLE_CENTRE = (100.0, 100.0)
CUT_FACE_CIRCLE_GRID_SIZE = 201
CUT_FACE_CIRCLE_TOE_RADIUS = 90.0
CUT_FACE_CIRCLE_LIP_RADIUS = 96.0
CUT_FACE_CIRCLE_RISE = 9.0
CUT_FACE_CIRCLE_VERTICES = 720
CUT_FACE_TIGHT_RADIUS = 10.0
CUT_FACE_BLOCKED_DEGREES = 40.0
CUT_FACE_YAW_TOLERANCE_DEGREES = 0.5
CUT_FACE_WEIGHTS = (2.0, 2.0, 2.0, 1.0, 1.0, 1.0)
CUT_FACE_PICKS = 10_000
CUT_FACE_SHARE_TOLERANCE = 0.02
CUT_FACE_PICK_SEEDS = 50
CUT_FACE_WEIGHT_MAGNITUDES = (5e-324, 1e-300, 1.0, 1e300)
CUT_FACE_BAD_WEIGHTS = (0, -1, -5e-324, float("nan"), float("inf"), float("-inf"), "1", True, None, 10**400)
CUT_FACE_BAD_PIECE_LISTS = (
    [],
    {},
    "FaceA",
    None,
    ["FaceA"],
    [None],
    [{"weight": 1}],
    [{"name": "", "weight": 1}],
    [{"name": 3, "weight": 1}],
    [{"name": "FaceA"}],
    [{"name": "FaceA", "weight": 1}, {"name": "FaceA", "weight": 2}],
    [{"name": "FaceA", "weight": 1e308}, {"name": "FaceB", "weight": 1e308}],
)
