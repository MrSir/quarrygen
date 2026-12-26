from typing import Any

import pytest

from quarrygen.services.layout.faces_section import CutFacesReader, CutFacesWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import CutFaces, FacePiece
from tests.constants.cut_faces import (
    CUT_FACE_BAD_PIECE_LISTS,
    CUT_FACE_BAD_WEIGHTS,
    CUT_FACE_VALUES,
    CUT_FACE_WALL_VALUES,
)

CUT_FACES_PATH = "layout.cut_faces"


def data(**overrides: Any) -> dict[str, Any]:
    values = {**CUT_FACE_VALUES, **overrides}
    values["straight_pieces"] = [
        {"name": piece.name, "weight": piece.weight} if isinstance(piece, FacePiece) else piece
        for piece in values["straight_pieces"]
    ]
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


def test_read_without_the_wall_fields_asks_for_no_toe_wall() -> None:
    faces = read(data())

    assert (0.0, 0.0) == (faces.toe_wall_height, faces.toe_wall_standoff)


def test_read_the_wall_fields() -> None:
    assert CutFaces(**CUT_FACE_VALUES, **CUT_FACE_WALL_VALUES) == read(data(**CUT_FACE_WALL_VALUES))


def test_write_gives_the_wall_fields_of_a_wall() -> None:
    faces = CutFaces(**CUT_FACE_VALUES, **CUT_FACE_WALL_VALUES)

    assert data(**CUT_FACE_WALL_VALUES) == CutFacesWriter().write(faces)


@pytest.mark.parametrize("key", list(CUT_FACE_WALL_VALUES))
@pytest.mark.parametrize("value", [-0.1, float("nan"), float("inf"), "1"])
def test_read_rejects_a_wall_value(key: str, value: Any) -> None:
    with pytest.raises(LayoutFormatError) as error_info:
        read(data(**{**CUT_FACE_WALL_VALUES, key: value}))

    assert f"{CUT_FACES_PATH}.{key}" == error_info.value.field_path


@pytest.mark.parametrize("weight", CUT_FACE_BAD_WEIGHTS)
def test_read_rejects_a_straight_piece_weight(weight: Any) -> None:
    values = data()
    values["straight_pieces"][1]["weight"] = weight

    with pytest.raises(LayoutFormatError) as error_info:
        read(values)

    assert f"{CUT_FACES_PATH}.straight_pieces[1].weight" == error_info.value.field_path


@pytest.mark.parametrize("pieces", CUT_FACE_BAD_PIECE_LISTS)
def test_read_rejects_a_straight_piece_list(pieces: Any) -> None:
    values = data()
    values["straight_pieces"] = pieces

    with pytest.raises(LayoutFormatError) as error_info:
        read(values)

    assert error_info.value.field_path.startswith(f"{CUT_FACES_PATH}.straight_pieces")


@pytest.mark.parametrize("weight", [5e-324, 1, 2.5, 1e308])
def test_read_takes_any_finite_weight_above_nought(weight: float) -> None:
    values = data()
    values["straight_pieces"] = [{"name": "FaceA", "weight": weight}]

    assert (FacePiece("FaceA", float(weight)),) == read(values).straight_pieces
