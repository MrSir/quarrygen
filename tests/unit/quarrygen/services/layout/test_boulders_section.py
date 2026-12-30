import re
from typing import Any

import pytest

from quarrygen.services.layout.boulders_section import BouldersReader, BouldersWriter
from quarrygen.services.layout.layout_fields import LayoutFields, LayoutFormatError
from quarrygen.services.layout.quarry_layout import BoulderFill, BoulderPiece
from tests.boulder_support import boulder_data
from tests.constants.boulders import BOULDER_BAD_PIECES, BOULDER_BAD_VALUES, BOULDER_DATA, BOULDER_GOOD_VALUES

BOULDERS_PATH = "layout.features.rock_garden.boulders"
FILL = BoulderFill(
    7,
    (
        BoulderPiece("Round", (0.5, 0.45, 0.35), 3.0),
        BoulderPiece("Long", (0.8, 0.45, 0.4), 2.0),
        BoulderPiece("Tall", (0.4, 0.35, 0.5), 1.0),
    ),
    (0.1, 0.5),
    (-0.1, 0.2),
    0.25,
    4000,
)


def read(data: dict[str, Any], depth: float = 0.5) -> BoulderFill:
    return BouldersReader().read(LayoutFields(data, BOULDERS_PATH), depth)


def piece_data(**overrides: Any) -> dict[str, Any]:
    return {"name": "Round", "half_extents": [0.5, 0.45, 0.35], "weight": 3.0, **overrides}


def test_read() -> None:
    assert FILL == read(boulder_data())


def test_write() -> None:
    assert BOULDER_DATA == BouldersWriter().write(FILL)


@pytest.mark.parametrize(("field", "value"), BOULDER_GOOD_VALUES)
def test_read_accepts_the_edges_of_each_range(field: str, value: Any) -> None:
    result = getattr(read(boulder_data(**{field: value})), field)

    assert (tuple(value) if isinstance(value, list) else value) == result


@pytest.mark.parametrize(("field", "value"), BOULDER_BAD_VALUES)
def test_read_rejects_a_bad_value_and_names_it(field: str, value: Any) -> None:
    with pytest.raises(LayoutFormatError, match=rf"^{re.escape(BOULDERS_PATH)}\.{field}(\[\d\])?: "):
        read(boulder_data(**{field: value}))


@pytest.mark.parametrize("depth", [0.1, 3.0])
def test_the_lowest_top_goes_down_to_the_depth_of_the_ditch(depth: float) -> None:
    assert (-depth, 0.2) == read(boulder_data(top=[-depth, 0.2]), depth).top
    with pytest.raises(LayoutFormatError, match=r"boulders\.top: "):
        read(boulder_data(top=[-depth - 0.000001, 0.2]), depth)


@pytest.mark.parametrize("half_extents", [[0.01, 0.01, 0.01], [100.0, 100.0, 100.0]])
def test_read_accepts_the_edges_of_the_half_extents(half_extents: list[float]) -> None:
    result = read(boulder_data(pieces=[piece_data(half_extents=half_extents)]))

    assert tuple(half_extents) == result.pieces[0].half_extents


@pytest.mark.parametrize(("field", "value"), BOULDER_BAD_PIECES)
def test_read_rejects_a_bad_piece_and_names_its_field(field: str, value: Any) -> None:
    pieces = [piece_data(name="Good"), piece_data(**{field: value})]

    with pytest.raises(LayoutFormatError, match=rf"^{re.escape(BOULDERS_PATH)}\.pieces\[1\]\.{field}(\[\d\])?: "):
        read(boulder_data(pieces=pieces))


@pytest.mark.parametrize(
    "pieces", [[piece_data(), piece_data()], [piece_data(weight=1.7e308), piece_data(name="B", weight=1.7e308)]]
)
def test_read_rejects_repeated_names_and_weights_without_a_finite_sum(pieces: list[dict[str, Any]]) -> None:
    with pytest.raises(LayoutFormatError, match=rf"^{re.escape(BOULDERS_PATH)}\.pieces: "):
        read(boulder_data(pieces=pieces))


@pytest.mark.parametrize("field", list(BOULDER_DATA))
def test_read_rejects_a_missing_value(field: str) -> None:
    data = {key: value for key, value in boulder_data().items() if key != field}

    with pytest.raises(LayoutFormatError, match=rf"^{re.escape(BOULDERS_PATH)}\.{field}: missing"):
        read(data)


@pytest.mark.parametrize("field", ["name", "half_extents", "weight"])
def test_read_rejects_a_missing_piece_value(field: str) -> None:
    piece = {key: value for key, value in piece_data().items() if key != field}

    with pytest.raises(LayoutFormatError, match=rf"\.pieces\[0\]\.{field}: missing"):
        read(boulder_data(pieces=[piece]))
