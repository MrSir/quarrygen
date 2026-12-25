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
