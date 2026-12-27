import math
import sys
from typing import Any

from quarrygen.constants import POINT_DIMENSIONS
from quarrygen.services.layout.quarry_layout import Point2


class LayoutFormatError(ValueError):
    def __init__(self, field_path: str, problem: str) -> None:
        super().__init__(f"{field_path}: {problem}")
        self.field_path = field_path


class LayoutFields:
    def __init__(self, value: Any, path: str) -> None:
        self._value = value
        self._path = path

    @property
    def path(self) -> str:
        return self._path

    def child_path(self, key: str) -> str:
        return f"{self._path}.{key}"

    def has(self, key: str) -> bool:
        return key in self._object()

    def section(self, key: str) -> "LayoutFields":
        return LayoutFields(self._required(key, dict, "an object"), self.child_path(key))

    def sections(self, key: str) -> tuple["LayoutFields", ...]:
        path = self.child_path(key)
        values = self._required(key, list, "a list")
        return tuple(LayoutFields(value, f"{path}[{index}]") for index, value in enumerate(values))

    def number(self, key: str) -> float:
        return self._number(self._present(key), self.child_path(key))

    def positive_number(self, key: str) -> float:
        value = self.number(key)
        if value <= 0.0:
            raise LayoutFormatError(self.child_path(key), f"must be greater than 0, is {value}")
        return value

    def non_negative_number(self, key: str) -> float:
        value = self.number(key)
        if value < 0.0:
            raise LayoutFormatError(self.child_path(key), f"must be at least 0, is {value}")
        return value

    def bounded_integer(self, key: str, lowest: int, highest: int) -> int:
        value = self.integer(key)
        if not lowest <= value <= highest:
            raise LayoutFormatError(self.child_path(key), f"must be between {lowest} and {highest}, is {value}")
        return value

    def pair(self, key: str) -> Point2:
        return self._point(self._required(key, list, "a list"), self.child_path(key))

    def positive_numbers(self, key: str, count: int) -> tuple[float, ...]:
        path = self.child_path(key)
        values = self._required(key, list, "a list")
        if len(values) != count:
            raise LayoutFormatError(path, f"must hold {count} numbers, holds {len(values)}")
        numbers = tuple(self._number(value, f"{path}[{index}]") for index, value in enumerate(values))
        if min(numbers) <= 0.0:
            raise LayoutFormatError(path, f"values must be greater than 0, are {list(numbers)}")
        return numbers

    def numbers(self, key: str, count: int) -> tuple[float, ...]:
        path = self.child_path(key)
        values = self._required(key, list, "a list")
        if len(values) != count:
            raise LayoutFormatError(path, f"must hold {count} numbers, holds {len(values)}")
        numbers = tuple(self._number(value, f"{path}[{index}]") for index, value in enumerate(values))
        return numbers

    def text(self, key: str) -> str:
        value = self._required(key, str, "a string")
        if not value:
            raise LayoutFormatError(self.child_path(key), "must not be empty")
        return str(value)

    def choice(self, key: str, options: tuple[str, ...]) -> str:
        value = self.text(key)
        if value not in options:
            raise LayoutFormatError(self.child_path(key), f"must be one of {list(options)}, is {value!r}")
        return value

    def texts(self, key: str) -> tuple[str, ...]:
        path = self.child_path(key)
        values = self._required(key, list, "a list")
        if not values:
            raise LayoutFormatError(path, "must not be empty")
        return tuple(self._text(value, f"{path}[{index}]") for index, value in enumerate(values))

    def check_unique(self, key: str, names: tuple[str, ...]) -> None:
        if len(set(names)) != len(names):
            raise LayoutFormatError(self.child_path(key), f"names must be unique, are {list(names)}")

    def check_total_weight(self, key: str, weights: tuple[float, ...]) -> None:
        if not math.isfinite(sum(weights)):
            raise LayoutFormatError(self.child_path(key), "weights must add up to a finite number")

    @staticmethod
    def _text(value: Any, path: str) -> str:
        if not isinstance(value, str) or not value:
            raise LayoutFormatError(path, "must be a non-empty string")
        return value

    def optional_number(self, key: str, default: float) -> float:
        return self.number(key) if self.has(key) else default

    def optional_non_negative_number(self, key: str, default: float) -> float:
        return self.non_negative_number(key) if self.has(key) else default

    def number_strictly_between(self, key: str, lowest: float, highest: float) -> float:
        value = self.number(key)
        if not lowest < value < highest:
            raise LayoutFormatError(
                self.child_path(key), f"must be greater than {lowest} and less than {highest}, is {value}"
            )
        return value

    def integer(self, key: str) -> int:
        value = self._required(key, int, "a whole number")
        if isinstance(value, bool):
            raise LayoutFormatError(self.child_path(key), "must be a whole number")
        return value

    def number_between(self, key: str, lowest: float, highest: float) -> float:
        value = self.number(key)
        if not lowest <= value <= highest:
            raise LayoutFormatError(self.child_path(key), f"must be between {lowest} and {highest}, is {value}")
        return value

    def positive_pair(self, key: str) -> Point2:
        path = self.child_path(key)
        pair = self._point(self._required(key, list, "a list"), path)
        if min(pair) <= 0.0:
            raise LayoutFormatError(path, f"values must be greater than 0, are {list(pair)}")
        return pair

    def points(self, key: str, min_count: int) -> tuple[Point2, ...]:
        path = self.child_path(key)
        values = self._required(key, list, "a list")
        if len(values) < min_count:
            raise LayoutFormatError(path, f"needs at least {min_count} points, has {len(values)}")
        return tuple(self._point(value, f"{path}[{index}]") for index, value in enumerate(values))

    def _point(self, value: Any, path: str) -> Point2:
        if not isinstance(value, list) or len(value) != POINT_DIMENSIONS:
            raise LayoutFormatError(path, f"must be a list of {POINT_DIMENSIONS} numbers")
        return (self._number(value[0], f"{path}[0]"), self._number(value[1], f"{path}[1]"))

    @staticmethod
    def _number(value: Any, path: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise LayoutFormatError(path, "must be a number")
        if not -sys.float_info.max <= value <= sys.float_info.max:
            raise LayoutFormatError(path, "must be finite")
        return float(value)

    def _required(self, key: str, expected_type: type, description: str) -> Any:
        value = self._present(key)
        if not isinstance(value, expected_type):
            raise LayoutFormatError(self.child_path(key), f"must be {description}")
        return value

    def _present(self, key: str) -> Any:
        values = self._object()
        if key not in values:
            raise LayoutFormatError(self.child_path(key), "missing")
        return values[key]

    def _object(self) -> dict[str, Any]:
        if not isinstance(self._value, dict):
            raise LayoutFormatError(self._path, "must be an object")
        return self._value
