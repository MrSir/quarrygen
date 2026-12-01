import math
from typing import Any

from quarrygen.constants import GEOMETRY_EPSILON, LAYOUT_GRADE_KEY, LAYOUT_UPHILL_DIRECTION_KEY
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Hillside


class HillsideReader:
    def read(self, fields: LayoutFields) -> Hillside:
        uphill_direction = fields.pair(LAYOUT_UPHILL_DIRECTION_KEY)
        if math.hypot(*uphill_direction) <= GEOMETRY_EPSILON:
            raise LayoutFormatError(fields.child_path(LAYOUT_UPHILL_DIRECTION_KEY), "must not be zero")
        return Hillside(fields.non_negative_number(LAYOUT_GRADE_KEY), uphill_direction)


class HillsideWriter:
    def write(self, hillside: Hillside) -> dict[str, Any]:
        return {
            LAYOUT_GRADE_KEY: hillside.grade,
            LAYOUT_UPHILL_DIRECTION_KEY: list(hillside.uphill_direction),
        }
