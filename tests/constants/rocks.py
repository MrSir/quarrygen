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
ROCK_BAD_VALUES: tuple[tuple[str, Any], ...] = (
    ("seed", 1.5),
    ("pieces", []),
    ("clearance", -1.0),
    ("area_clearance", -0.5),
    ("sink", -0.1),
    ("scale_jitter", 1.0),
    ("scale_jitter", -0.1),
    ("tilt_degrees", 46.0),
    ("tilt_degrees", float("nan")),
    ("floor_rocks", -1),
    ("floor_rocks", 1.5),
)
ROCK_BAD_NESTED: tuple[tuple[str, str, Any], ...] = (
    ("toe_piles", "spacing", 0.0),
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
