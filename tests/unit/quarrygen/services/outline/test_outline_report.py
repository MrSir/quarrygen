from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.layout.quarry_layout import MapSize, QuarryLayout
from quarrygen.services.outline.outline_report import OutlineReportFormatter
from tests.constants.layout import UNIT_SQUARE_MAP_SIZE


def test_format(square_points: FloatArray, square_polyline: FloatArray) -> None:
    layout = QuarryLayout(MapSize(*UNIT_SQUARE_MAP_SIZE), tuple((float(x), float(y)) for x, y in square_points))

    report = OutlineReportFormatter().format(layout, square_polyline)

    assert (
        "map 1000.0 x 1000.0 m\n"
        "outline 4 control points, 4 polyline segments\n"
        "length 40.0 m, area 100 m2\n"
        "bounding box 10.0 x 10.0 m, from (100.0, 200.0) to (110.0, 210.0)\n"
        "edge margins west 100.0, east 890.0, south 200.0, north 790.0 m"
    ) == report


def test_format_area_ignores_winding(square_points: FloatArray, square_polyline: FloatArray) -> None:
    layout = QuarryLayout(MapSize(*UNIT_SQUARE_MAP_SIZE), tuple((float(x), float(y)) for x, y in square_points))

    report = OutlineReportFormatter().format(layout, square_polyline[::-1])

    assert "length 40.0 m, area 100 m2" == report.splitlines()[2]
