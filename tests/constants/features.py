FEATURES_LAYOUT_FILE = "terraced_circle_features_layout.json"
FEATURE_SAFETY_BERM = (1.5, 8.0, 0.6, -4.5, 2.0, 2.0, "LooseDirt", 2.0)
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
MASK_DISTANCE_HUGE_REACH = 1.7e308
MASK_DISTANCE_GRID_STEPS = (
    (0.0, 0.5, 0),
    (0.1, 0.5, 1),
    (2.0, 0.5, 4),
    (2.1, 0.5, 5),
    (4.5, 0.5, 9),
    (100.0, 0.5, 9),
    (1.7e308, 1.0, 9),
    (1.7e308, 0.5, 9),
    (float("inf"), 1.0, 9),
)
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
BERM_TEST = (1.5, 8.0, 0.6, -4.0, 2.0, 2.0, "LooseDirt", 6.0)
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

RUBBLE_TEST = ("test_rubble", 0.0, 0, 2.0, 0.8, 6.0, 5.0, 3.0, 0.9, 0.5, 4.0, "Gravel")
RUBBLE_GRID_SHAPE = (81, 101)
RUBBLE_ORIGIN = (30.0, 40.0)
RUBBLE_TOP_HEIGHT = 27.0
RUBBLE_BOTTOM_HEIGHT = 15.0
RUBBLE_FACE_WIDTH = 3.0
RUBBLE_HIGH_SECTION = (0.0, 0.0, 3.125, 22.2, 19.7)
RUBBLE_WALL_SLOPE = 4.6
RUBBLE_WALL_ROUNDING = 0.8
RUBBLE_WALL_SHELF_WIDTHS = (12.0, 13.0)
RUBBLE_WALL_ANGLE = -170.0
RUBBLE_WALL_UPPER = ("upper_rubble", RUBBLE_WALL_ANGLE, 0, -5.0, 0.78, 10.0, 5.0, 5.0, 0.9, 0.5, 4.0, "Gravel")
RUBBLE_WALL_LOWER = ("lower_rubble", RUBBLE_WALL_ANGLE, 1, -5.0, 0.78, 10.0, 5.0, 5.0, 0.9, 0.5, 4.0, "Gravel")
RUBBLE_CORE_TOLERANCE = 1e-6
RUBBLE_NEAR_SHELF_WIDTHS = (14.0, 14.0)
RUBBLE_FAR_SHELF_WIDTHS = (25.0, 25.0)
RUBBLE_NEAR_CREST_RADIUS = 6.0
WALL_LANE_BANK_SLOPE = 0.9
RUBBLE_LAYOUT_SLOPE = {
    "name": "lower_rubble_slope",
    "angle_degrees": -170.0,
    "face": "lower",
    "edge_offset": 1.0,
    "slope": 0.78,
    "width": 10.0,
    "foot_radius": 5.0,
    "crest_radius": 5.0,
    "bank_slope": 0.9,
    "berm_height": 0.5,
    "berm_width": 4.0,
    "surface": "Gravel",
}

FEATURES = "quarrygen.services.features.features"
FEATURE_SET_COLLABORATORS = (
    "pit_height_field",
    "sample_outline",
    "NormalLines",
    "NormalLineSearch",
    "RoadPaths",
    "FaceTopEdge",
    "GridWindows",
    "MaskDistance",
    "ClimbLaneSurveyor",
    "RubbleSlopeSurveyor",
    "climb_lanes",
    "road_network",
    "cut_lips",
    "CutEdge",
    "FeatureSetBuilder",
)

FEATURE_CLASSES = (
    "LobeHollowFeature",
    "ScreeCollapseFeature",
    "SpoilHeapFeature",
    "StartPadFeature",
    "SafetyBermFeature",
    "OuterBermFeature",
    "BermGaps",
    "RoundedRamp",
    "sample_outline",
    "vertex_grid",
    "FeatureSet",
)

ROCK_GARDEN_DATA = {
    "centre": [30.0, 20.0],
    "length": 20.0,
    "width": 10.0,
    "angle_degrees": 30.0,
    "depth": 0.5,
    "side_width": 2.0,
    "surface": "Rock",
}
ROCK_GARDEN_GRID_SHAPE = (41, 61)
ROCK_GARDEN_GROUND_GRADE = (0.02, 0.01)
ROCK_GARDEN_PIT_CENTRE = (250.0, 250.0)
ROCK_GARDEN_ANGLES = (0.0, 30.0)
ROCK_GARDEN_FLOOR_SIZE = (16.0, 6.0)
ROCK_GARDEN_FLOOR_SIZE_TOLERANCE = 1.0
ROCK_GARDEN_SLOPE_SHARE = 0.05
ROCK_GARDEN_WALL_CENTRES = ((250.0, 180.0), (320.0, 250.0), (200.0, 300.0), (600.0, 250.0), (-50.0, -50.0))
ROCK_GARDEN_WALL_SIZE = (100.0, 10.0)
ROCK_GARDEN_FLOOR_ROCKS = 200
ROCK_GARDEN_ROCK_MARGIN = 6.0
ROCK_GARDEN_FAR_TRAIL = ((10.0, 10.0), (20.0, 10.0))
