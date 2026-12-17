from typing import Any

import pytest

from quarrygen.services.layout.faces_section import CutFacesReader, CutFacesWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import CutFaces
from tests.constants import CUT_FACE_VALUES

CUT_FACES_PATH = "layout.cut_faces"


def data(**overrides: Any) -> dict[str, Any]:
    values = {**CUT_FACE_VALUES, **overrides}
    values["straight_pieces"] = list(values["straight_pieces"])
    return values


def read(values: dict[str, Any]) -> CutFaces:
    return CutFacesReader().read(LayoutFields(values, CUT_FACES_PATH))


def test_read() -> None:
    assert CutFaces(**CUT_FACE_VALUES) == read(data())


def test_write_gives_what_read_takes() -> None:
    assert data() == CutFacesWriter().write(CutFaces(**CUT_FACE_VALUES))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("overlap", 10.0),
        ("scale_jitter", 1.0),
        ("piece_width", 0.0),
        ("piece_height", -1.0),
        ("max_hover", 0.0),
        ("corner_threshold_degrees", 0.0),
        ("bottom_setback", -0.1),
        ("lip_standoff", float("nan")),
        ("max_hover", float("inf")),
        ("straight_pieces", []),
        ("in_corner_piece", ""),
        ("seed", 1.5),
    ],
)
def test_read_rejects(key: str, value: Any) -> None:
    values = data()
    values[key] = value

    with pytest.raises(LayoutFormatError) as error_info:
        read(values)

    assert error_info.value.field_path.startswith(f"{CUT_FACES_PATH}.{key}")


@pytest.mark.parametrize("key", list(CUT_FACE_VALUES))
def test_read_rejects_a_missing_field(key: str) -> None:
    values = data()
    del values[key]

    with pytest.raises(LayoutFormatError) as error_info:
        read(values)

    assert f"{CUT_FACES_PATH}.{key}" == error_info.value.field_path
