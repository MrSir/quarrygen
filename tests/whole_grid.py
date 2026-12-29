from quarrygen.services.geometry.arrays import FloatArray
from quarrygen.services.roads.road_carver import GridWindow, GridWindows
from tests.constants.geometry import WHOLE_GRID_REACH


class WholeGridWindows(GridWindows):
    def around(self, centreline: FloatArray, reach: float) -> GridWindow:
        return super().around(centreline, max(reach, WHOLE_GRID_REACH))
