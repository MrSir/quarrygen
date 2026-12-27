from typing import Any

import pytest

from quarrygen.constants import LAYOUT_FACE_NAMES
from quarrygen.services.layout.features_section import FeaturesReader, FeaturesWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import RubbleSlope
from quarrygen.services.layout.rubble_slopes_section import RubbleSlopesReader, RubbleSlopesWriter
from tests.constants.features import RUBBLE_LAYOUT_SLOPE

PATH = "layout.features"
SLOPE = RubbleSlope("lower_rubble_slope", -170.0, 1, 1.0, 0.78, 10.0, 5.0, 5.0, 0.9, 0.5, 4.0, "Gravel")


def data(**changes: Any) -> dict[str, Any]:
    return {"rubble_slopes": [{**RUBBLE_LAYOUT_SLOPE, **changes}]}


def read(values: dict[str, Any]) -> tuple[RubbleSlope, ...]:
    return RubbleSlopesReader().read(LayoutFields(values, PATH))


def test_read() -> None:
    assert (SLOPE,) == read(data())


@pytest.mark.parametrize("values", [{}, {"rubble_slopes": []}])
def test_read_without_rubble_slopes_gives_none(values: dict[str, Any]) -> None:
    assert () == read(values)


@pytest.mark.parametrize("name", list(LAYOUT_FACE_NAMES))
def test_read_takes_either_face(name: str) -> None:
    assert LAYOUT_FACE_NAMES[name] == read(data(face=name))[0].face


@pytest.mark.parametrize("key", ["foot_radius", "crest_radius", "berm_height", "edge_offset"])
def test_read_accepts_zero(key: str) -> None:
    assert 0.0 == getattr(read(data(**{key: 0}))[0], key)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("name", "", "must not be empty"),
        ("surface", "", "must not be empty"),
        ("angle_degrees", "west", "must be a number"),
        ("face", "middle", "must be one of ['upper', 'lower'], is 'middle'"),
        ("edge_offset", None, "must be a number"),
        ("slope", 0.0, "must be greater than 0.0 and less than 1.0, is 0.0"),
        ("slope", 1.0, "must be greater than 0.0 and less than 1.0, is 1.0"),
        ("slope", float("nan"), "must be finite"),
        ("width", 0.0, "must be greater than 0, is 0.0"),
        ("foot_radius", -1.0, "must be at least 0, is -1.0"),
        ("crest_radius", -1.0, "must be at least 0, is -1.0"),
        ("bank_slope", 0.0, "must be greater than 0, is 0.0"),
        ("berm_height", -0.5, "must be at least 0, is -0.5"),
        ("berm_width", 0.0, "must be greater than 0, is 0.0"),
        ("berm_width", float("inf"), "must be finite"),
        ("width", True, "must be a number"),
    ],
)
def test_read_rejects_bad_values(key: str, value: Any, message: str) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        read(data(**{key: value}))

    assert f"{PATH}.rubble_slopes[0].{key}: {message}" == str(error_info.value)


@pytest.mark.parametrize("key", list(RUBBLE_LAYOUT_SLOPE))
def test_read_rejects_a_missing_value(key: str) -> None:
    values = data()
    del values["rubble_slopes"][0][key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(values)

    assert f"{PATH}.rubble_slopes[0].{key}: missing" == str(error_info.value)


def test_read_rejects_repeated_names() -> None:
    with pytest.raises(LayoutFormatError, match="rubble_slopes: names must be unique"):
        read({"rubble_slopes": [RUBBLE_LAYOUT_SLOPE, RUBBLE_LAYOUT_SLOPE]})


def test_write() -> None:
    assert [RUBBLE_LAYOUT_SLOPE] == RubbleSlopesWriter().write((SLOPE,))


def test_the_features_section_reads_and_writes_its_rubble_slopes(features_data: dict[str, Any]) -> None:
    features_data["rubble_slopes"] = [RUBBLE_LAYOUT_SLOPE]
    features = FeaturesReader().read(LayoutFields(features_data, PATH))

    assert (SLOPE,) == features.rubble_slopes
    assert features_data == FeaturesWriter().write(features)
