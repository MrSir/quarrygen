BUILD_TERRAIN_FIXTURE = "build_terrain_result"
BUILD_LAYOUT_FILE = "terraced_circle_build_layout.json"
BUILD_OUTPUT_FILE = "quarry_build.json"
BUILD_PLAYABLE_BOUNDS = (0.5, 0.25, 1.5, 1.75)

SURFACE_NAMES = ("Dirt", "Stones", "LooseDirt", "Gravel", "MudShallow", "MudDeep", "HardDirt", "Rock", "Grass")
SURFACE_ZONES = ("Grass", "Rock", "Gravel", "HardDirt")
FOREST_ROAD_CLEARANCE = 4.0
FOREST_BAND_WIDTH = 30.0
FOREST_TRAIL = (1.5, 1.5, ((130.0, 200.0), (110.0, 300.0), (180.0, 400.0)), "LooseDirt", 0.15, 1.5)
VIEWPOINT_FIELDS = (
    "name",
    "angle_degrees",
    "radius",
    "fence_length",
    "fence_offset",
    "sign_distance",
    "sign_offset",
)
FOREST_VIEWPOINTS = (
    ("west_viewpoint", 150.0, 8.0, 12.0, 4.5, 9.5, 1.8),
    ("north_west_viewpoint", 120.0, 8.0, 12.0, 4.5, 9.5, 1.8),
)
ANCHOR_START_MAX_SLOPE = 0.05
ANCHOR_ENTRANCE = (20.0, 40.0)
ANCHOR_COURSE = ("balance", (("start", (235.0, 225.0)), ("lane_start", (245.0, 225.0)), ("lane_end", (255.0, 232.0))))
ANCHOR_PICK_UP = ("pick_up", "pick_up_heap", 6.0, (240.0, 260.0))
ANCHOR_ROUTE_SPACING = 20.0
ANCHOR_ROUTE_RIM_TARGET = (130.0, 200.0)
ANCHOR_ROUTE_ANCHORS = ("main_climb_start", "balance_start")
ANCHOR_ROUTE_PATHS = ("entrance_road", "rim_road", "trail")

NEAREST_POINTS = (
    ((12.0, 4.0), (3.0, 4.0)),
    ((-3.0, -3.0), (0.0, 0.0)),
    ((1.5, 1.0), (1.5, 0.0)),
    ((5.0, 2.0), (3.0, 2.0)),
)
RIM_ROAD_SQUARE = ((0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0), (0.0, 0.0))

ANCHOR_GRID_SIZE = 10.0
ANCHOR_PLANE = (2.0, 0.1, 0.2)
ANCHOR_POSITION = (3.5, 4.25)
ANCHOR_HEADINGS = (((2.0, 1.0), 0.0), ((1.0, 2.0), 90.0), ((0.0, 1.0), 180.0), ((1.0, 0.0), -90.0), ((2.0, 2.0), 45.0))

ROUTE_END_STATIONS = ((None, 50.0, 450.0), (True, 50.0, -350.0), (False, 50.0, 450.0))
ROUTE_UNWRAPPED_STATIONS = (
    (None, 50.0, (0.0, 50.0), 350.0),
    (True, 50.0, (0.0, 50.0), -50.0),
    (None, 300.0, (50.0, 0.0), 450.0),
    (True, 300.0, (50.0, 0.0), 50.0),
    (False, 100.0, (100.0, 50.0), 150.0),
)

BUILD_HEIGHT_TOLERANCE = 0.2
BUILD_RIM_TOLERANCE = 0.25
BUILD_TRAIL_CORNER_TOLERANCE = 3.0
BUILD_TRAIL_GRADE_TOLERANCE = 0.02
BUILD_ANCHOR_NAMES = (
    "main_climb_start",
    "main_climb_start_gate",
    "main_climb_top_gate",
    "short_climb_start",
    "short_climb_start_gate",
    "short_climb_top_gate",
    "balance_start",
    "balance_lane_start",
    "balance_lane_end",
    "pick_up_start",
    "pick_up_exit_gate",
    "boom_gate",
    "free_roam_start",
    "west_viewpoint",
    "north_west_viewpoint",
    "west_viewpoint_sign",
    "north_west_viewpoint_sign",
)
LANE_TOE_TOLERANCE = 0.05

QUARRY_BUILD = "quarrygen.services.build.quarry_build"

SHAPE = (3, 4)
BUILD_FULL_GRID_POINTS = 251_001
