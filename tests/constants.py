from typing import Any

FIXTURES_FOLDER = "fixtures"
CIRCLE_LAYOUT_FILE = "circle_layout.json"
ROUNDED_RECTANGLE_LAYOUT_FILE = "rounded_rectangle_layout.json"
SAVED_LAYOUT_FILE = "saved_layout.json"
MISSING_LAYOUT_FILE = "missing_layout.json"

CIRCLE_CENTRE = (250.0, 250.0)
CIRCLE_RADIUS = 100.0
CIRCLE_CONTROL_POINT_COUNT = 16
CIRCLE_MAP_SIZE = (500.0, 500.0)
CIRCLE_OUTSIDE_OFFSET = 50.0
CIRCLE_SAMPLING_TOLERANCE = 0.1
DENSE_CIRCLE_VERTEX_COUNT = 3600
DENSE_CIRCLE_TOLERANCE = 1e-3

ROUNDED_RECTANGLE_CONTROL_POINT_COUNT = 12

CONTROL_POINT_TOLERANCE = 1e-3
FLOAT_TOLERANCE = 1e-9
SPACING_TOLERANCE = 1e-6
COARSE_SPACING = 4.0
SPACING_MIN_SHARE = 0.5

UNIT_SQUARE_SIDE = 10.0
UNIT_SQUARE_ORIGIN = (100.0, 200.0)
UNIT_SQUARE_MAP_SIZE = (1000.0, 1000.0)
UNIT_SQUARE_BOUNDS = (50.0, 60.0, 950.0, 940.0)
UNEVEN_SPACING = 3.0
UNEVEN_SPACING_SPAN_COUNT = 4
TALL_TILE_SIZE = 1000.0
TILE_SIZES = (1.0, 7.0, 32.0, TALL_TILE_SIZE)

RANDOM_SEED = 1234
RANDOM_POINT_COUNT = 2000
GRID_STEP = 5.0
GRID_MARGIN = 60.0

TANGENT_STEP = 1e-6
TANGENT_TOLERANCE = 1e-3

CLI_SPACING = 2.5
CLI_TOO_SMALL_SPACING = "0.001"
CLI_USAGE_EXIT_CODE = 2
CLI_REPORT = "report text"
CLI_LOAD_PROBLEM = "broken layout"
CLI_REPORT_LINE_COUNT = 5

TERRACED_CIRCLE_LAYOUT_FILE = "terraced_circle_layout.json"

TERRACE_FLOOR_HEIGHT = 2.0
TERRACE_BENCH_HEIGHTS = (15.0, 12.0)
TERRACE_FACE_SLOPE = 1.5
TERRACE_FACE_ROUNDING = 3.0
SHELF_MIN_WIDTH = 12.0
SHELF_MAX_WIDTH = 15.0
WIDE_SPOTS = ((-90.0, 25.0), (150.0, 20.0))
HILLSIDE_GRADE = 0.04
HILLSIDE_UPHILL_DIRECTION = (0.0, 1.0)
DISTANCE_NOISE = (7, 3.0, 80.0)
FACE_NOISE = (11, 0.4, 10.0)

UPPER_FACE_START = 3.0
UPPER_FACE_END = 13.0
LOWER_FACE_START = 25.0
LOWER_FACE_END = 33.0
SHELF_MIDDLE_DEPTH = 19.0
UPPER_FACE_MIDDLE_DEPTH = 8.0
LOWER_FACE_MIDDLE_DEPTH = 29.0
FAR_OUTSIDE_DISTANCE = 50.0
DEEP_INSIDE_DEPTH = 60.0
PROFILE_SAMPLE_STEP = 1.0
PROFILE_SAMPLE_PHASES = (0.0, 0.25, 0.5, 0.75)
FINE_SAMPLE_STEP = 0.01
DERIVATIVE_STEP = 1e-6
DERIVATIVE_TOLERANCE = 1e-4

RAMP_START = 2.0
RAMP_END = 8.0
RAMP_ROUNDINGS = (0.0, 0.5, 1.0, 2.9)
RAMP_ROUNDING = 1.0

ANGLE_SAMPLE_COUNT = 3601
SINGLE_WIDE_SPOT = (0.0, 10.0)
WRAP_WIDE_SPOT = (175.0, 18.0)
WRAP_TEST_ANGLES = (-175.0, 165.0)

PLANE_BASE_POINT = (10.0, 20.0)
PLANE_GRADE = 0.05
PLANE_UPHILL_DIRECTION = (3.0, 4.0)
PLANE_SCALED_UPHILL_DIRECTION = (30.0, 40.0)
PLANE_UPHILL_OFFSET = (30.0, 40.0)
PLANE_ACROSS_OFFSET = (-40.0, 30.0)
PLANE_UPHILL_RISE = 2.5
NORTH_NORTH_EAST = (0.2, 1.0)
DIAMOND_POLYLINE = ((0.0, -10.0), (10.0, 0.0), (0.0, 10.0), (-10.0, 0.0), (0.0, -10.0))

NOISE_SEED = 42
NOISE_OTHER_SEED = 43
NOISE_AMPLITUDE = 2.0
NOISE_WAVELENGTH = 25.0
NOISE_AREA = 400.0
NOISE_GRID_STEP = 3.7
NOISE_MIN_SPREAD_SHARE = 0.1
NOISE_CONTINUITY_STEP = 1e-7
NOISE_CONTINUITY_TOLERANCE = 1e-5
NOISE_SHAPE = (3, 4, 5)
NOISE_SINGLE_POINT_COUNT = 10
NOISE_LATTICE_CELL_RANGE = 10

L_SHAPE_POLYLINE = ((0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0), (0.0, 0.0))
L_SHAPE_CENTROID = (2.5 / 3.0, 2.5 / 3.0)
TRIANGLE_POLYLINE = ((0.0, 0.0), (6.0, 0.0), (0.0, 3.0), (0.0, 0.0))
TRIANGLE_CENTROID = (2.0, 1.0)

GRID_WIDTH = 6.0
GRID_DEPTH = 4.0
GRID_SPACING = 2.0

SAMPLER_HEIGHTS = ((0.0, 1.0, 4.0), (2.0, 5.0, 9.0))
SAMPLER_POINTS = ((0.3, 0.7), (3.1, 5.9), (7.99, 2.5), (8.0, 6.0), (5.5, 0.0))
LINEAR_FIELD_COEFFICIENTS = (3.0, 2.0, 1.0)

FACE_SLOPE_TOLERANCE = 0.05
RAY_ANGLE_STEP_DEGREES = 5.0
RAY_SAMPLE_STEP = 0.05
RAY_LENGTH = 150.0
NOISY_SHELF_RUN_SHARE = 0.75
HEIGHT_TOLERANCE = 1e-9
FLOOR_FLATNESS_TOLERANCE = 1e-6
COARSE_HEIGHT_SPACING = 2.0

PIT_DISTANCES = (-5.0, -20.0)
PIT_DISTANCE_NOISE = (0.5, -0.25)
PIT_SHELF_WIDTHS = (12.0, 14.0)
PIT_RISES = (1.0, 3.0)
PIT_PROFILE_HEIGHTS = (20.0, 10.0)
PIT_FACE_WEIGHTS = (0.5, 0.0)
PIT_FACE_NOISE = (0.2, 0.4)
PIT_ANGLES = (0.1, 0.2)

BENT_PATH = ((0.0, 0.0), (3.0, 0.0), (3.0, 4.0))
BENT_PATH_LENGTHS = (0.0, 3.0, 7.0)
BENT_PATH_STATIONS = (-1.0, 0.0, 1.5, 3.0, 5.0, 7.0, 9.0)
BENT_PATH_POINTS = ((0.0, 0.0), (0.0, 0.0), (1.5, 0.0), (3.0, 0.0), (3.0, 2.0), (3.0, 4.0), (3.0, 4.0))
BUMP_VALUES = (0.0, 0.0, 3.0, 0.0, 0.0)
SPIKE_VALUES = (1.0, 0.0, 4.0, 0.0, 2.0, 5.0)
SMOOTHING_WINDOWS = (3, 5, 9, 21)

ROADS_LAYOUT_FILE = "terraced_circle_roads_layout.json"
ROADS_SHELF_MIN_WIDTH = 18.0
ROADS_SHELF_MAX_WIDTH = 21.0
ROAD_SURFACES = ("Dirt", "Stones")
ROAD_CROSSFALL = 0.02
ROAD_SHOULDER = (4.0, 1.5)
ROAD_SMOOTHING_LENGTH = 30.0
ROAD_LINK_LENGTH = 30.0
RIM_ROAD = (8.0, 18.0)
ENTRANCE_ROAD_WIDTH = 8.0
ENTRANCE_ROAD_POINTS = ((250.0, 0.0), (252.0, 60.0))
SHELF_LOOP_WIDTH = 8.0
ENTRANCE_RAMP = (10.0, 0.09, -80.0, True, 5.0)
FLOOR_RAMP = (10.0, 0.09, 75.0, False, -5.0)

ROAD_CIRCLE_VERTEX_COUNT = 628
RAMP_FACE_DEPTHS = (0.0, 10.0, 25.0, 35.0)
RAMP_FACE_HEIGHTS = (30.0, 15.0, 15.0, 0.0)
RAMP_TERRACE_DEPTHS = (-1000.0, 0.0, 10.0, 25.0, 35.0, 1000.0)
RAMP_TERRACE_COORDINATES = (-100.0, 0.0, 1.0, 2.0, 3.0, 99.5)
RAMP_HEIGHT_TOLERANCE = 1e-6
RAMP_POSITION_TOLERANCE = 0.5

CARVE_GRID_SHAPE = (41, 61)
CARVE_ROAD_START = (15.0, 20.0)
CARVE_ROAD_END = (45.0, 20.0)
CARVE_ROAD_WIDTH = 4.0
CARVE_ROAD_HEIGHT = 10.0
CARVE_HIGH_CORNER = 12.0
CARVE_EDGE_MISMATCH = 0.1
CARVE_TERRAIN_GRADE = 1.0
CARVE_OFF_GRID_CENTRE_Y = 20.5

GRADE_BASELINE = 5.0
MIN_RAMP_GRADE = 0.08
MAX_RAMP_GRADE = 0.10
MIN_FLOOR_RAMP_ANGLE_DEGREES = 120.0
JUNCTION_COUNT = 7
JUNCTION_DISTANCE_TOLERANCE = 0.5
JUNCTION_HEIGHT_TOLERANCE = 0.05
LEVEL_ACROSS_ROAD_STEPS = 17
SHOULDER_SLOPE_TOLERANCE = 0.05
CORNER_CELLS = 20

FEATURES_LAYOUT_FILE = "terraced_circle_features_layout.json"
FEATURE_SAFETY_BERM = (1.5, 8.0, 0.6, -4.5, 2.0, 2.0, "LooseDirt")
FEATURE_LOBE_HOLLOW = ((275.0, 215.0), 15.0, 1.5, 6.0, 6.0, "MudDeep", "MudShallow")
FEATURE_SCREE_COLLAPSE = (0.0, 1, 14.0, 0.75, 0.5, 3.0, "Gravel")
FEATURE_SCREE_FACE_NAME = "lower"
FEATURE_SPOIL_SURFACE = "LooseDirt"
FEATURE_SPOIL_ROUNDING = 1.5
FEATURE_PICK_UP_HEAP = ("pick_up_heap", (215.0, 255.0), 4.0, 3.0, 0.7)
FEATURE_LONG_SIDE = (0.0, 35.0, 0.25)
FEATURE_NORTH_HEAP = ("north_heap", (265.0, 285.0), 5.0, 3.0, 0.75)
FEATURE_START_PAD = ((235.0, 225.0), 6.0, 3.0, "HardDirt")
FEATURE_OUTER_BERM = (30.0, 10.0, 1.2, 30.0, "Rock")
FEATURE_AREA_NAMES = (
    "lobe_hollow_water",
    "lobe_hollow_mud",
    "scree_collapse",
    "pick_up_heap",
    "north_heap",
    "start_pad",
    "safety_berm",
    "outer_berm",
)

FALLOFF_FRACTIONS = (-0.5, 0.0, 0.5, 1.0, 1.5)
FALLOFF_VALUES = (1.0, 1.0, 0.5, 0.0, 0.0)
MASK_DISTANCE_SHAPE = (7, 9)
MASK_DISTANCE_SEED = (3, 4)
MASK_DISTANCE_REACH = 2.0
POLYLINE_BETWEEN_STATIONS = ((1.0, 5.0), (0.0, 7.0), (3.0, 3.5), (4.0, 6.0))
POLYLINE_BETWEEN_PATHS = (
    ((1.0, 0.0), (3.0, 0.0), (3.0, 2.0)),
    ((0.0, 0.0), (3.0, 0.0), (3.0, 4.0)),
    ((3.0, 0.0), (3.0, 0.5)),
    ((3.0, 1.0), (3.0, 3.0)),
)

FEATURE_GRID_SHAPE = (41, 61)
FEATURE_FLOOR_HEIGHT = 2.0
FEATURE_SHELF_HEIGHT = 14.0
FEATURE_FACE_SLOPE = 1.5
BERM_TEST = (1.5, 8.0, 0.6, -4.0, 2.0, 2.0, "LooseDirt")
BERM_RIM_EDGE_X = 12.0
BERM_LIP_EDGE_X = 30.0
BERM_GAP_ROWS = 10
BERM_PEAK_TOLERANCE = 0.1
BERM_SLOPE_STEP = 0.01
GAP_TAPER = 4.0
GAP_DISTANCES = (0.0, 2.0, 4.0, 6.0)
GAP_FACTORS = (0.0, 0.5, 1.0, 1.0)
LOBE_TEST = ((20.0, 20.0), 10.0, 1.5, 4.0, 8.0, "MudDeep", "MudShallow")
LOBE_RADII = (0.0, 5.0, 10.0, 12.0)
LOBE_DIPS = (1.5, 0.75, 0.0, 0.0)
SCREE_TEST = (0.0, 1, 10.0, 0.75, 0.5, 3.0, "Gravel")
SCREE_EDGE_Y = 20.0
SCREE_EDGE = ((0.0, 20.0), (60.0, 20.0))
SCREE_SECTION = (25.0, 35.0)
SCREE_MIDDLE_COLUMN = 30
SCREE_SIDE_COLUMNS = (5, 55)
SCREE_STATIONS = (20.0, 25.0, 30.0, 35.0, 41.0)
SCREE_LATERAL_EXCESS = (5.0, 0.0, 0.0, 0.0, 6.0)
SCREE_SECTION_SPACING = 50.0
SCREE_LINE_COUNT = 10
SCREE_CENTRE_INDEX = 9
SCREE_SECTION_INDICES = (7, 8, 9, 0, 1)
SCREE_STRAIGHT_EDGE = ((0.0, 0.0), (200.0, 0.0))
SCREE_MIDDLE_POINT = (80.0, 3.0)
SCREE_SLOPE_TOLERANCE = 1e-6
SCREE_SETBACK = 4.5
HEAP_TEST = ("test_heap", (30.0, 20.0), 4.0, 3.0, 0.8)
HEAP_LONG_SIDE = (0.0, 40.0, 0.25)
HEAP_WRAP_LONG_SIDE = (170.0, 40.0, 0.25)
HEAP_ROUNDING = 1.0
HEAP_SLOPE_TOLERANCE = 0.01
BIKE_LENGTH = 2.5
PAD_TEST = ((30.0, 20.0), 6.0, 4.0, "HardDirt")
PAD_PLANE_GRADE = (0.1, 0.05)
PAD_FLATNESS_TOLERANCE = 1e-9
OUTER_TEST = (20.0, 5.0, 1.2, 10.0, "Rock")
OUTER_MAP_SIZE = (100.0, 80.0)
OUTER_BOUNDS = (25.0, 25.0, 75.0, 55.0)
OUTER_MIDDLE_ROW = 40
OUTER_RIDGE_COLUMNS = (25, 75)
OUTER_RIDGE_ROWS = (25, 55)
OUTER_MIDDLE_COLUMN = 50
OUTER_PROFILE_STEPS = 15
OUTER_CLIMBS = (0.0, 2.5, 5.0, 10.0, 20.0)
OUTER_RISES = (0.0, 0.75, 3.0, 9.0, 21.0)
OUTER_EDGE_POINTS = (
    (25.0, 40.0),
    (75.0, 40.0),
    (50.0, 25.0),
    (50.0, 55.0),
    (40.0, 40.0),
    (70.0, 50.0),
    (20.0, 40.0),
    (80.0, 40.0),
    (50.0, 20.0),
    (22.0, 21.0),
)
OUTER_EDGE_DISTANCES = (0.0, 0.0, 0.0, 0.0, 15.0, 5.0, 5.0, 5.0, 5.0, 5.0)
OUTER_SLOPE_TOLERANCE = 1e-6
SAFETY_BERM_NOISE_AMPLITUDE = 3.0

FEATURE_GRADIENT_TOLERANCE = 0.02
FEATURE_SLOPE_TOLERANCE = 0.03
FEATURE_MIN_FACE_SLOPE = 1.2
FEATURE_SCREE_SIDE_ANGLES = (-20.0, -15.0, -10.0, 10.0, 15.0, 20.0)
FEATURE_RAY_LENGTH = 200.0
FEATURE_RAY_STEP = 0.25
FEATURE_STEP_LENGTH = 1.0
FEATURE_FLATNESS_TOLERANCE = 1e-6
FEATURE_RUN_LENGTH = 40.0
FEATURE_OUTER_SAMPLE_SHARE = 0.25

BUILD_LAYOUT_FILE = "terraced_circle_build_layout.json"
BUILD_OUTPUT_FILE = "quarry_build.json"
BUILD_PLAYABLE_BOUNDS = (0.5, 0.25, 1.5, 1.75)
CLIMB_MAIN_LANE = ("main_climb", 40.0, 0.7, 8.0, 3.0, 6.0, 12.0, "LooseDirt")
CLIMB_MAIN_LANE_FACES = (("upper", 0.0), ("lower", 7.0))
CLIMB_SHORT_LANE = ("short_climb", 0.0, 0.65, 8.0, 3.0, 6.0, 12.0, "Gravel")
CLIMB_SHORT_LANE_FACES = (("lower", 6.0),)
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

LANE_TEST = ("test_lane", 30.0, 0.5, 8.0, 4.0, 6.0, 12.0, "LooseDirt")
LANE_SECTIONS = ((-6.0, 0.0, 10.0, 17.0, 12.0, 0.5), (14.0, 20.0, 40.0, 12.0, 2.0, 0.5))
LANE_SECTION_STATIONS = (-8.0, -6.0, 0.0, 5.0, 10.0, 12.0)
LANE_SECTION_HEIGHTS = (17.0, 17.0, 17.0, 14.5, 12.0, 12.0)
LANE_SECTION_OUTSIDE = (2.0, 0.0, 0.0, 0.0, 0.0, 2.0)
LANE_SECTION_WEIGHTS = (0.5, 1.0, 1.0, 1.0, 1.0, 0.5)
LANE_PROFILE_STATIONS = (-6.0, 5.0, 12.0, 30.0, 42.0)
LANE_PROFILE_HEIGHTS = (17.0, 14.5, 12.0, 7.0, 2.0)
LANE_PROFILE_WEIGHTS = (1.0, 1.0, 0.5, 1.0, 0.5)
LANE_LATERALS = (0.0, 4.0, 6.0, 8.0, 10.0)
LANE_LATERAL_WEIGHTS = (1.0, 1.0, 0.5, 0.0, 0.0)
LANE_ORIGIN = (10.0, 25.0)
LANE_GRID_SHAPE = (51, 71)
LANE_LINE_ORIGIN = (10.0, 20.0)
LANE_LINE_DIRECTION = (0.0, -1.0)
LANE_LINE_UPHILL_YAW = 90.0
LANE_FACE_BOTTOMS = (15.0, 2.0)
LANE_TERRAIN_TOP = 30.0
LANE_SURVEY_SPACING = 0.5
LANE_COORDINATE_SCALE = 10.0
LANE_SURVEY_FACES = ((0.0, -26.0, -20.0, 10.0, 30.0, 15.0), (7.0, 15.0, 21.0, 37.0, 10.0, 2.0))
LANE_BLENDS = (3.0, 5.0)
LANE_SECTION_SLOPE_DISTANCES = (8.0, 6.0, 0.0, 0.0, 0.0, 2.0)
LANE_PROFILE_SLOPE_STATIONS = (-6.0, 5.0, 12.0, 13.0, 30.0, 42.0)
LANE_PROFILE_SLOPE_DISTANCES = (6.0, 0.0, 2.0, 7.0, 0.0, 2.0)
LANE_RUN_OUT_ROOMS = (0.5, 1.0, 2.0, 4.0, 6.0)
LANE_ROAD_FACTOR_SAMPLES = 41
LANE_ROAD_EDGE_STATION = -2.0
LANE_ROAD_EDGE_OFFSET = 1e-3
LANE_ROAD_EDGE_FACTOR_LIMIT = 1e-4

ZONE_COORDINATES = (-3.0, -0.01, 0.0, 0.5, 0.99, 1.0, 1.5, 1.99, 2.0, 2.5, 2.99, 3.0, 99.5)
ZONE_NAMES = (
    "outside",
    "outside",
    "face",
    "face",
    "face",
    "shelf",
    "shelf",
    "shelf",
    "face",
    "face",
    "face",
    "floor",
    "floor",
)

OPEN_SPLINE_POINTS = ((0.0, 0.0), (40.0, -5.0), (70.0, 20.0), (55.0, 60.0), (10.0, 45.0))
OPEN_SPLINE_BAD_POINTS: tuple[tuple[tuple[float, float], ...], ...] = (
    (),
    ((1.0, 2.0),),
    ((0.0, 0.0), (float("nan"), 1.0)),
    ((0.0, 0.0), (1.0, float("inf"))),
)
CURVED_PATH_CORNERS = ((0.0, 0.0), (20.0, 0.0), (20.0, 20.0), (40.0, 20.0))
CURVED_PATH_SPACING = 1.0
CURVED_PATH_BULGE = 0.5
TRAIL_CARVE_GRID_SHAPE = (41, 41)
TRAIL_CARVE_SLOPE = 0.3
TRAIL_CARVE_MAX_GRADE = 0.15
TRAIL_CARVE_CROSSFALL = 0.02
TRAIL_CARVE_TRAIL_ROW = 10.0
TRAIL_CARVE_TRAIL_SPAN = (4.0, 34.0)
TRAIL_CARVE_RIM_POINT = (20.0, 30.0)
TRAIL_CARVE_VIEWPOINT = ("test_viewpoint", 0.0, 3.0, 10.0, 4.0, 6.0, 1.0)
TRAIL_CARVE_BERM_ROWS = (18, 21)
TRAIL_CARVE_FLAT_ROWS = (9, 12)
FOREST_WIDE_BAND = 1000.0
FOREST_NARROW_BAND = 3.0
FOREST_TEST = (
    2.0,
    FOREST_WIDE_BAND,
    (2.0, 1.0, ((0.0, 0.0), (1.0, 1.0)), "LooseDirt", 0.2, 1.0),
    ("test_viewpoint", 0.0, 3.0, 10.0, 4.5, 6.0, 1.0),
)
FOREST_BAND_ROAD_WIDTH = 2.0
FOREST_BAND_ROW = 0
FOREST_BAND_TRAIL_COLUMNS = (18, 19)
FOREST_BAND_ROAD_COLUMNS = (26, 27, 33, 34)
FOREST_GRID_SHAPE = (21, 41)
FOREST_RIM_OFFSET = 2.0
FOREST_ROAD_COLUMN = 30
FOREST_TRAIL_X = 15.0
FOREST_RIM_POINT = (25.0, 10.0)
FOREST_MASK_CELLS = (
    (0, 12, 0),
    (0, 13, 0),
    (0, 17, 0),
    (0, 18, 1),
    (0, 27, 1),
    (0, 28, 0),
    (0, 30, 0),
    (0, 32, 0),
    (0, 33, 1),
    (10, 20, 0),
    (12, 20, 0),
    (13, 20, 1),
    (7, 25, 0),
    (6, 25, 1),
)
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
