from typing import Any

CUT_FACE_VALUES: dict[str, Any] = {
    "seed": 3,
    "straight_pieces": ("FaceA", "FaceB"),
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
