from typing import Any

ROCK_DATA: dict[str, Any] = {
    "seed": 1,
    "pieces": [
        {"name": "Small", "size": 0.3, "weight": 6.0},
        {"name": "Medium", "size": 1.0, "weight": 3.0},
        {"name": "Large", "size": 2.5, "weight": 1.0},
    ],
    "clearance": 1.0,
    "area_clearance": 3.0,
    "sink": 0.15,
    "scale_jitter": 0.15,
    "tilt_degrees": 10.0,
    "toe_piles": {
        "pieces": ["Small", "Large"],
        "spacing": 20.0,
        "rocks_per_pile": {"min": 4, "max": 6},
        "length": 8.0,
        "standoff": 1.2,
        "depth": 4.0,
    },
    "heap_piles": {"heaps": ["west_heap"], "piles": 4, "rocks_per_pile": {"min": 3, "max": 5}, "radius": 2.5},
    "floor_rocks": 12,
}
ROCK_FOOT_RUBBLE: dict[str, Any] = {
    "pieces": ["Small", "Medium"],
    "coverage": 0.6,
    "stretch": 20.0,
    "rocks_per_metre": 3.0,
    "depth": 2.5,
}
ROCK_HEAP: dict[str, Any] = {
    "name": "west_heap",
    "centre": (60.0, 60.0),
    "height": 4.0,
    "top_radius": 3.0,
    "slope": 0.5,
}
ROCK_LINE_LENGTH = 100.0
ROCK_LINE_Y = 10.0
ROCK_LINE_HEIGHT = 2.0
ROCK_GRID_SHAPE = (121, 121)
ROCK_GRID_SPACING = 1.0
ROCK_GROUND_HEIGHT = 5.0
ROCK_FLOOR_LOW = (20.0, 30.0)
ROCK_FLOOR_HIGH = (100.0, 110.0)
ROCK_FLOOR_SPLIT_X = 60.0
ROCK_ROAD_ROW = 60
ROCK_TOLERANCE = 1e-9
ROCK_FOOT_SEEDS = 40
ROCK_FOOT_RUNS = ((0.0, 100.0), (10.0, 35.0), (4.0, 5.0))
ROCK_FOOT_REACH = 0.3
ROCK_FOOT_ROOMY_SHARE = 1e-4
ROCK_FOOT_SPREAD = (0.6, 1.4)
ROCK_SPACING_SEEDS = 50
ROCK_SPACING_POINTS = 80
ROCK_SPACING_LARGEST = 2.5
ROCK_SPACING_HALF_WIDTH = 6.0
ROCK_SPACING_CASES: tuple[tuple[tuple[float, float], float, float], ...] = (
    ((10.0, 10.0), 2.5, 2.5),
    ((10.0, 10.0), 2.5, 0.3),
    ((10.0, 10.0), 0.3, 2.5),
    ((0.0, 0.0), 2.5, 2.5),
    ((-2.5, 2.5), 1.0, 2.5),
    ((2.4999, 7.5001), 2.5, 2.5),
    ((600.0, 600.0), 0.001, 0.001),
)
ROCK_SPACING_SHARES = ((0.0, False), (0.5, False), (0.999, False), (1.001, True), (3.0, True))
ROCK_TINY_SIZES = (0.001, 1e-307, 5e-324)
ROCK_CROWDED_FLOOR = 400
ROCK_LARGEST_SIZE = 1000.0
ROCK_NOT_FINITE = (float("nan"), float("inf"), float("-inf"))
ROCK_LIMITS: tuple[tuple[tuple[str | int, ...], str, float, float], ...] = (
    (("pieces", 0, "size"), "pieces[0].size", 1000.0, 1000.1),
    (("pieces", 2, "size"), "pieces[2].size", 1000.0, 1.7e308),
    (("sink",), "sink", 1.0, 1.01),
    (("sink",), "sink", 0.0, -0.01),
    (("toe_piles", "spacing"), "toe_piles.spacing", 1.0, 0.99),
    (("toe_piles", "spacing"), "toe_piles.spacing", 1.7e308, 5e-324),
)
ROCK_EXTREME_LAYOUTS: tuple[tuple[tuple[str | int, ...], float], ...] = (
    (("pieces", 0, "size"), 5e-324),
    (("sink",), 0.0),
    (("sink",), 1.0),
    (("toe_piles", "spacing"), 1.0),
    (("toe_piles", "length"), 0.0),
    (("toe_piles", "length"), 1.7e308),
    (("toe_piles", "standoff"), 1.7e308),
    (("toe_piles", "depth"), 1.7e308),
    (("heap_piles", "radius"), 0.0),
    (("heap_piles", "radius"), 1.7e308),
)
ROCK_FOOT_LIMITS: tuple[tuple[str, float, float], ...] = (
    ("coverage", 0.0, 1.0),
    ("stretch", 1.0, 1.7e308),
    ("rocks_per_metre", 0.0, 20.0),
    ("depth", 0.0, 1.7e308),
)
ROCK_BAD_FOOT_RUBBLE: tuple[tuple[str, Any], ...] = (
    ("pieces", []),
    ("pieces", ["Huge"]),
    ("pieces", "Small"),
    ("coverage", -0.01),
    ("coverage", 1.01),
    ("stretch", 0.99),
    ("stretch", 0.0),
    ("rocks_per_metre", -0.01),
    ("rocks_per_metre", 20.01),
    ("depth", -0.01),
    *(
        (key, value)
        for key in ("coverage", "stretch", "rocks_per_metre", "depth")
        for value in (float("nan"), float("inf"), float("-inf"), "1", None, True)
    ),
)
ROCK_BAD_VALUES: tuple[tuple[str, Any], ...] = (
    ("seed", 1.5),
    ("pieces", []),
    ("clearance", -1.0),
    ("area_clearance", -0.5),
    ("sink", -0.1),
    *(("sink", value) for value in (float("nan"), float("inf"), float("-inf"), "1", None, True)),
    ("scale_jitter", 1.0),
    ("scale_jitter", -0.1),
    ("tilt_degrees", 46.0),
    ("tilt_degrees", float("nan")),
    ("floor_rocks", -1),
    ("floor_rocks", 1.5),
)
ROCK_BAD_NESTED: tuple[tuple[str, str, Any], ...] = (
    ("toe_piles", "spacing", 0.0),
    *(("toe_piles", "spacing", value) for value in (float("nan"), float("inf"), float("-inf"), "1", None, True)),
    ("toe_piles", "pieces", ["Huge"]),
    ("toe_piles", "length", -1.0),
    ("toe_piles", "standoff", -1.0),
    ("toe_piles", "depth", float("inf")),
    ("toe_piles", "rocks_per_pile", {"min": 5, "max": 4}),
    ("toe_piles", "rocks_per_pile", {"min": -1, "max": 4}),
    ("heap_piles", "heaps", []),
    ("heap_piles", "piles", -1),
    ("heap_piles", "radius", -1.0),
)
