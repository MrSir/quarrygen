PICK_COUNT = 10_000
PICK_SHARE_TOLERANCE = 0.02
PICK_SEEDS = 50
PICK_WEIGHTS = (2.0, 2.0, 2.0, 1.0, 1.0, 1.0)
PICK_WEIGHT_MAGNITUDES = (5e-324, 1e-300, 1.0, 1e300, 1.7976931348623157e308)
PICK_WEIGHT_SETS = (
    (1.0,),
    (5e-324,),
    (1.0, 1.0),
    (2.0, 1.0),
    (0.001, 1000.0),
    (1e300, 1e-300),
    (1.0, 0.0, 1.0),
    (5e-324, 1e-323),
    PICK_WEIGHTS,
)
PICK_UNUSABLE_WEIGHTS = ((float("nan"), 1.0), (1.0, float("nan")), (float("inf"), 1.0), (1.0, float("inf")))
