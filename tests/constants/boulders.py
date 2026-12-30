from typing import Any

from quarrygen.constants import BOULDER_MAX_COUNT, BOULDER_MAX_SIZE, BOULDER_MIN_SIZE

BOULDER_DATA: dict[str, Any] = {
    "seed": 7,
    "pieces": [
        {"name": "Round", "half_extents": [0.5, 0.45, 0.35], "weight": 3.0},
        {"name": "Long", "half_extents": [0.8, 0.45, 0.4], "weight": 2.0},
        {"name": "Tall", "half_extents": [0.4, 0.35, 0.5], "weight": 1.0},
    ],
    "size": [0.1, 0.5],
    "top": [-0.1, 0.2],
    "overlap": 0.25,
    "max_count": 4000,
}
BOULDER_GAME_PIECES: tuple[dict[str, Any], ...] = (
    {"name": "BoulderSmallA", "half_extents": [0.1, 0.161, 0.084], "weight": 3.0},
    {"name": "BoulderSmallB", "half_extents": [0.162, 0.154, 0.081], "weight": 3.0},
    {"name": "BoulderSmallC", "half_extents": [0.157, 0.137, 0.144], "weight": 3.0},
    {"name": "BoulderMediumA", "half_extents": [0.534, 0.5, 0.376], "weight": 1.0},
    {"name": "BoulderMediumB", "half_extents": [0.428, 0.531, 0.279], "weight": 1.0},
    {"name": "BoulderMediumC", "half_extents": [0.523, 0.527, 0.451], "weight": 1.0},
)
BOULDER_GAME_ANGLE = 0.0
BOULDER_GARDEN_CENTRE = (30.4, 20.3)
BOULDER_GARDEN_ANGLE = 30.0
BOULDER_GROUND_SHAPE = (41, 61)
BOULDER_GROUND_LEVEL = 12.0
BOULDER_GROUND_GRADE = (0.004, -0.003)
BOULDER_DITCH_SEEDS = range(1, 21)
BOULDER_DITCH_MAX_COUNT = 4000
BOULDER_DITCH_MAX_SECONDS = 60.0
BOULDER_CLASS_SHARE = 0.1
BOULDER_CLASS_LIMITS = (0.2, 0.35)
BOULDER_TOLERANCE = 1e-6
BOULDER_SMALL_SEEDS = 20
BOULDER_COVERED_SHARE = 0.9
BOULDER_COVERED_TOLERANCE = 0.02
BOULDER_COVERED_POINTS = 5000

WHEEL_CHECK_RADIUS = 0.34
WHEEL_CHECK_HALF_WIDTH = 0.045
WHEEL_CHECK_HEADINGS = 8
WHEEL_CHECK_RIM = 0.3
WHEEL_CHECK_SPACING = 0.025
WHEEL_CHECK_EVERYWHERE = 1
WHEEL_CHECK_PROBED = 2
WHEEL_CHECK_FINE_STEP = 0.01
WHEEL_CHECK_FINE_ROWS = 10
WHEEL_CHECK_FINE_POINTS = 60
WHEEL_CHECK_FINE_SEED = 3

BOULDER_EXTREMES: tuple[dict[str, Any], ...] = (
    {"size": [BOULDER_MIN_SIZE, 0.2], "max_count": BOULDER_MAX_COUNT},
    {"size": [0.1, BOULDER_MAX_SIZE]},
    {"size": [1.999999, BOULDER_MAX_SIZE]},
    {"size": [0.3, 0.300001]},
    {"top": [-0.5, 0.2]},
    {"top": [0.199999, 0.2]},
    {"top": [0.0, 1.0]},
    {"overlap": 0.0},
    {"overlap": 0.5},
    {"max_count": BOULDER_MAX_COUNT},
    {"pieces": [{"name": "Ball", "half_extents": [0.01, 0.01, 0.01], "weight": 1e-300}]},
    {"pieces": [{"name": "Huge", "half_extents": [100.0, 80.0, 60.0], "weight": 1e300}]},
    {"pieces": [{"name": "Flat", "half_extents": [0.5, 0.4, 0.1], "weight": 1.0}]},
    {"seed": 0},
    {"seed": -5},
    {"seed": 2**80},
)
BOULDER_GARDEN_EXTREMES: tuple[dict[str, Any], ...] = (
    {"depth": 0.1},
    {"depth": 3.0},
    {"side_width": 2.999999},
    {"length": 4.0, "width": 9.0},
    {"angle_degrees": -180.0},
    {"angle_degrees": 90.0},
)

_NOT_NUMBERS: tuple[Any, ...] = (float("nan"), float("inf"), float("-inf"), "1", None, True)
BOULDER_BAD_VALUES: tuple[tuple[str, Any], ...] = (
    *(("seed", value) for value in (1.5, float("nan"), "1", None, True)),
    *(("size", value) for value in ([0.049999, 0.5], [0.1, 2.000001], [0.3, 0.3], [0.5, 0.1], [0.0, 0.5], [-0.1, 0.5])),
    *(("top", value) for value in ([-0.500001, 0.2], [-0.1, 1.000001], [0.1, 0.1], [0.2, -0.1])),
    *(("overlap", value) for value in (-0.000001, 0.500001, *_NOT_NUMBERS)),
    *(("max_count", value) for value in (0, -1, 20_001, 1.5, *_NOT_NUMBERS)),
    *((key, [value, 0.2]) for key in ("size", "top") for value in _NOT_NUMBERS),
    *((key, [0.1, value]) for key in ("size", "top") for value in _NOT_NUMBERS),
    *((key, value) for key in ("size", "top") for value in ([], [0.1], [0.1, 0.2, 0.3], 0.1, None)),
    *(("pieces", value) for value in ([], None, "Round", [3])),
)
BOULDER_BAD_PIECES: tuple[tuple[str, Any], ...] = (
    *(("name", value) for value in ("", 3, None)),
    *(("weight", value) for value in (0.0, -1.0, *_NOT_NUMBERS)),
    *(
        ("half_extents", value)
        for value in (
            [0.009999, 0.5, 0.5],
            [0.5, 100.000001, 0.5],
            [0.5, 0.5, 0.0],
            [-0.5, 0.5, 0.5],
            [0.5, 0.5],
            [0.5, 0.5, 0.5, 0.5],
            [],
            None,
            *([0.5, 0.5, value] for value in _NOT_NUMBERS),
        )
    ),
)
BOULDER_GOOD_VALUES: tuple[tuple[str, Any], ...] = (
    *(("size", value) for value in ([0.05, 0.5], [0.1, 2.0], [1.999999, 2.0])),
    *(("top", value) for value in ([-0.5, 0.2], [-0.1, 1.0], [0.199999, 0.2])),
    *(("overlap", value) for value in (0.0, 0.5)),
    *(("max_count", value) for value in (1, 20_000)),
    *(("seed", value) for value in (0, -5, 2**80)),
)

BOULDER_PILE_SHAPE = (41, 61)
BOULDER_PILE_MIDDLE = 20 * 61 + 30
PROBE_GRID_SHAPE = (121, 121)
PROBE_HOLE_CENTRE = (1.5, 1.25)
PROBE_ROCK_HEIGHT = 0.04
PROBE_HOLE_RADIUS = 0.2
PROBE_NARROW_RADIUS = 0.1
PROBE_SLOT_SIZE = (0.5, 0.14)
