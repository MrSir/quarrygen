import dataclasses
import math
from typing import Any

import pytest

from quarrygen.constants import LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.layout.features_section import FeaturesReader, FeaturesWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import Features, RockGarden
from tests.constants.features import FEATURE_SAFETY_BERM, ROCK_GARDEN_DATA

FEATURES_PATH = "layout.features"


def read(data: dict[str, Any]) -> Features:
    return FeaturesReader().read(LayoutFields(data, FEATURES_PATH))


def read_value(features: Features, path: tuple[str | int, ...]) -> Any:
    value: Any = features
    for key in path:
        value = value[key] if isinstance(key, int) else getattr(value, key)
    return value


def set_value(data: dict[str, Any], path: tuple[str | int, ...], value: Any) -> None:
    section: Any = data
    for key in path[:-1]:
        section = section[key]
    section[path[-1]] = value


def test_read(features_data: dict[str, Any], features: Features) -> None:
    assert features == read(features_data)


@pytest.mark.parametrize(("face", "expected"), [("upper", UPPER_FACE_INDEX), ("lower", LOWER_FACE_INDEX)])
def test_read_scree_face(face: str, expected: int, features_data: dict[str, Any]) -> None:
    features_data["scree_collapse"]["face"] = face

    assert expected == read(features_data).scree_collapse.face


def test_read_takes_a_ramp_taper_of_its_own(features_data: dict[str, Any]) -> None:
    features_data["safety_berm"]["ramp_taper"] = 12.0

    berm = read(features_data).safety_berm

    assert (2.0, 12.0) == (berm.gap_taper, berm.ramp_taper)


@pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf")])
def test_read_rejects_a_bad_ramp_taper(value: float, features_data: dict[str, Any]) -> None:
    features_data["safety_berm"]["ramp_taper"] = value

    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.safety_berm\.ramp_taper: must be"):
        read(features_data)


def test_a_ramp_taper_of_its_own_round_trips(features_data: dict[str, Any]) -> None:
    features_data["safety_berm"]["ramp_taper"] = 12.0

    assert features_data == FeaturesWriter().write(read(features_data))


def test_read_heap_without_a_long_side(features_data: dict[str, Any]) -> None:
    assert read(features_data).spoil_heaps.heaps[1].long_side is None


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("spoil_heaps", "heaps", 0, "top_radius"), 0.0),
        (("spoil_heaps", "rounding"), 0.0),
        (("scree_collapse", "fan_spread"), 0.0),
        (("safety_berm", "rim_offset"), 0.0),
        (("safety_berm", "lip_offset"), -3.0),
        (("outer_berm", "curve_length"), 30.0),
    ],
)
def test_read_accepts_edge_values(path: tuple[str | int, ...], value: float, features_data: dict[str, Any]) -> None:
    set_value(features_data, path, value)

    assert value == read_value(read(features_data), path)


def test_read_accepts_a_berm_at_the_steepest_rideable_slope(features_data: dict[str, Any]) -> None:
    height, width = FEATURE_SAFETY_BERM[:2]
    features_data["safety_berm"]["max_slope"] = math.pi * height / width

    assert math.pi * height / width == read(features_data).safety_berm.max_slope


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("safety_berm", "width"), 6.0, "safety_berm.width: gives a steepest slope of 0.785, more than max_slope 0.6"),
        (("safety_berm", "height"), 0.0, "safety_berm.height: must be greater than 0, is 0.0"),
        (("safety_berm", "width"), -8.0, "safety_berm.width: must be greater than 0, is -8.0"),
        (("safety_berm", "max_slope"), 0.0, "safety_berm.max_slope: must be greater than 0, is 0.0"),
        (("safety_berm", "gap_taper"), 0.0, "safety_berm.gap_taper: must be greater than 0, is 0.0"),
        (("safety_berm", "rim_offset"), "back", "safety_berm.rim_offset: must be a number"),
        (("safety_berm", "surface"), "", "safety_berm.surface: must not be empty"),
        (("lobe_hollow", "water_radius"), 15.0, "lobe_hollow.water_radius: must be less than radius (15.0), is 15.0"),
        (("lobe_hollow", "water_radius"), 20.0, "lobe_hollow.water_radius: must be less than radius (15.0), is 20.0"),
        (("lobe_hollow", "radius"), 0.0, "lobe_hollow.radius: must be greater than 0, is 0.0"),
        (("lobe_hollow", "depth"), -1.0, "lobe_hollow.depth: must be greater than 0, is -1.0"),
        (("lobe_hollow", "water_radius"), 0.0, "lobe_hollow.water_radius: must be greater than 0, is 0.0"),
        (("lobe_hollow", "mud_width"), 0.0, "lobe_hollow.mud_width: must be greater than 0, is 0.0"),
        (("lobe_hollow", "centre"), [1.0], "lobe_hollow.centre: must be a list of 2 numbers"),
        (("lobe_hollow", "surfaces", "water"), "", "lobe_hollow.surfaces.water: must not be empty"),
        (("lobe_hollow", "surfaces", "mud"), 3, "lobe_hollow.surfaces.mud: must be a string"),
        (
            ("scree_collapse", "face"),
            "middle",
            "scree_collapse.face: must be one of ['upper', 'lower'], is 'middle'",
        ),
        (("scree_collapse", "top_width"), 0.0, "scree_collapse.top_width: must be greater than 0, is 0.0"),
        (("scree_collapse", "slope"), 0.0, "scree_collapse.slope: must be greater than 0, is 0.0"),
        (("scree_collapse", "fan_spread"), -0.5, "scree_collapse.fan_spread: must be at least 0, is -0.5"),
        (("scree_collapse", "blend"), 0.0, "scree_collapse.blend: must be greater than 0, is 0.0"),
        (("scree_collapse", "angle_degrees"), None, "scree_collapse.angle_degrees: must be a number"),
        (("scree_collapse", "surface"), "", "scree_collapse.surface: must not be empty"),
        (("spoil_heaps", "heaps"), [], "spoil_heaps.heaps: needs at least 1 heap"),
        (("spoil_heaps", "rounding"), -1.0, "spoil_heaps.rounding: must be at least 0, is -1.0"),
        (("spoil_heaps", "surface"), "", "spoil_heaps.surface: must not be empty"),
        (("spoil_heaps", "heaps", 0, "name"), "", "spoil_heaps.heaps[0].name: must not be empty"),
        (("spoil_heaps", "heaps", 1, "height"), 0.0, "spoil_heaps.heaps[1].height: must be greater than 0, is 0.0"),
        (
            ("spoil_heaps", "heaps", 0, "top_radius"),
            -1.0,
            "spoil_heaps.heaps[0].top_radius: must be at least 0, is -1.0",
        ),
        (("spoil_heaps", "heaps", 1, "slope"), 0.0, "spoil_heaps.heaps[1].slope: must be greater than 0, is 0.0"),
        (
            ("spoil_heaps", "heaps", 0, "long_side", "spread_degrees"),
            0.0,
            "spoil_heaps.heaps[0].long_side.spread_degrees: must be greater than 0.0 and less than 180.0, is 0.0",
        ),
        (
            ("spoil_heaps", "heaps", 0, "long_side", "spread_degrees"),
            180.0,
            "spoil_heaps.heaps[0].long_side.spread_degrees: must be greater than 0.0 and less than 180.0, is 180.0",
        ),
        (
            ("spoil_heaps", "heaps", 0, "long_side", "slope"),
            0.0,
            "spoil_heaps.heaps[0].long_side.slope: must be greater than 0, is 0.0",
        ),
        (("spoil_heaps", "heaps", 0, "long_side"), [], "spoil_heaps.heaps[0].long_side: must be an object"),
        (("spoil_heaps", "heaps"), {}, "spoil_heaps.heaps: must be a list"),
        (("start_pad", "radius"), 0.0, "start_pad.radius: must be greater than 0, is 0.0"),
        (("start_pad", "blend"), 0.0, "start_pad.blend: must be greater than 0, is 0.0"),
        (("start_pad", "surface"), "", "start_pad.surface: must not be empty"),
        (("outer_berm", "curve_length"), 31.0, "outer_berm.curve_length: must be at most width (30.0), is 31.0"),
        (("outer_berm", "width"), 0.0, "outer_berm.width: must be greater than 0, is 0.0"),
        (("outer_berm", "curve_length"), 0.0, "outer_berm.curve_length: must be greater than 0, is 0.0"),
        (("outer_berm", "slope"), 0.0, "outer_berm.slope: must be greater than 0, is 0.0"),
        (("outer_berm", "gap_taper"), -1.0, "outer_berm.gap_taper: must be greater than 0, is -1.0"),
        (("outer_berm", "surface"), "", "outer_berm.surface: must not be empty"),
        (("safety_berm",), [], "safety_berm: must be an object"),
    ],
)
def test_read_rejects_bad_values(
    path: tuple[str | int, ...], value: Any, message: str, features_data: dict[str, Any]
) -> None:
    set_value(features_data, path, value)

    with pytest.raises(LayoutFormatError) as error_info:
        read(features_data)

    assert f"{FEATURES_PATH}.{message}" == str(error_info.value)


@pytest.mark.parametrize(
    "path",
    [
        ("safety_berm",),
        ("lobe_hollow",),
        ("scree_collapse",),
        ("spoil_heaps",),
        ("start_pad",),
        ("outer_berm",),
        ("safety_berm", "height"),
        ("safety_berm", "width"),
        ("safety_berm", "max_slope"),
        ("safety_berm", "rim_offset"),
        ("safety_berm", "lip_offset"),
        ("safety_berm", "gap_taper"),
        ("safety_berm", "surface"),
        ("lobe_hollow", "centre"),
        ("lobe_hollow", "radius"),
        ("lobe_hollow", "depth"),
        ("lobe_hollow", "water_radius"),
        ("lobe_hollow", "mud_width"),
        ("lobe_hollow", "surfaces"),
        ("lobe_hollow", "surfaces", "water"),
        ("lobe_hollow", "surfaces", "mud"),
        ("scree_collapse", "angle_degrees"),
        ("scree_collapse", "face"),
        ("scree_collapse", "top_width"),
        ("scree_collapse", "slope"),
        ("scree_collapse", "fan_spread"),
        ("scree_collapse", "blend"),
        ("scree_collapse", "surface"),
        ("spoil_heaps", "surface"),
        ("spoil_heaps", "rounding"),
        ("spoil_heaps", "heaps"),
        ("start_pad", "centre"),
        ("start_pad", "radius"),
        ("start_pad", "blend"),
        ("start_pad", "surface"),
        ("outer_berm", "width"),
        ("outer_berm", "curve_length"),
        ("outer_berm", "slope"),
        ("outer_berm", "gap_taper"),
        ("outer_berm", "surface"),
    ],
)
def test_read_rejects_missing_values(path: tuple[str, ...], features_data: dict[str, Any]) -> None:
    section = features_data
    for key in path[:-1]:
        section = section[key]
    del section[path[-1]]

    with pytest.raises(LayoutFormatError) as error_info:
        read(features_data)

    assert f"{FEATURES_PATH}.{'.'.join(path)}: missing" == str(error_info.value)


@pytest.mark.parametrize("key", ["name", "centre", "height", "top_radius", "slope"])
def test_read_rejects_a_heap_missing_a_value(key: str, features_data: dict[str, Any]) -> None:
    del features_data["spoil_heaps"]["heaps"][1][key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(features_data)

    assert f"{FEATURES_PATH}.spoil_heaps.heaps[1].{key}: missing" == str(error_info.value)


@pytest.mark.parametrize("key", ["angle_degrees", "spread_degrees", "slope"])
def test_read_rejects_a_long_side_missing_a_value(key: str, features_data: dict[str, Any]) -> None:
    del features_data["spoil_heaps"]["heaps"][0]["long_side"][key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(features_data)

    assert f"{FEATURES_PATH}.spoil_heaps.heaps[0].long_side.{key}: missing" == str(error_info.value)


def test_write(features_data: dict[str, Any], features: Features) -> None:
    assert features_data == FeaturesWriter().write(features)


@pytest.mark.parametrize(("face", "expected"), [(UPPER_FACE_INDEX, "upper"), (LOWER_FACE_INDEX, "lower")])
def test_write_scree_face_name(face: int, expected: str, features: Features) -> None:
    scree = dataclasses.replace(features.scree_collapse, face=face)

    assert (
        expected
        == FeaturesWriter().write(dataclasses.replace(features, scree_collapse=scree))["scree_collapse"]["face"]
    )


def test_write_leaves_out_a_missing_long_side(features: Features) -> None:
    assert ("long_side" in FeaturesWriter().write(features)["spoil_heaps"]["heaps"][1]) is False


def test_write_then_read_round_trips(features: Features) -> None:
    assert features == read(FeaturesWriter().write(features))


def test_read_without_a_rock_garden_gives_none(features_data: dict[str, Any]) -> None:
    assert read(features_data).rock_garden is None


def test_read_takes_the_rock_garden(features_data: dict[str, Any]) -> None:
    features_data["rock_garden"] = ROCK_GARDEN_DATA

    assert RockGarden((30.0, 20.0), 20.0, 10.0, 30.0, 0.5, 2.0, "Rock") == read(features_data).rock_garden


@pytest.mark.parametrize("value", [None, [], 1.0])
def test_read_rejects_a_rock_garden_that_is_no_object(value: object, features_data: dict[str, Any]) -> None:
    features_data["rock_garden"] = value

    with pytest.raises(LayoutFormatError, match=r"^layout\.features\.rock_garden: must be an object"):
        read(features_data)


def test_write_leaves_out_a_missing_rock_garden(features: Features) -> None:
    assert "rock_garden" not in FeaturesWriter().write(features)


def test_write_puts_in_the_rock_garden(features: Features) -> None:
    garden = RockGarden((30.0, 20.0), 20.0, 10.0, 30.0, 0.5, 2.0, "Rock")

    assert ROCK_GARDEN_DATA == FeaturesWriter().write(dataclasses.replace(features, rock_garden=garden))["rock_garden"]
