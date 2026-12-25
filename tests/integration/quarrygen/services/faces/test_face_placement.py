import dataclasses

import numpy as np
import pytest_mock

from quarrygen.services.build.quarry_build import QuarryBuilder, build
from quarrygen.services.layout.quarry_layout import CutFaces, QuarryLayout
from tests.constants.cut_faces import CUT_FACE_VALUES, CUT_FACE_WALL_VALUES


def with_cut_faces(layout: QuarryLayout) -> QuarryLayout:
    return dataclasses.replace(layout, cut_faces=CutFaces(**CUT_FACE_VALUES))


def test_build_places_pieces_off_every_ramp_scree_and_climb(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    open_ground = mocker.spy(QuarryBuilder, "open_ground")

    result = build(with_cut_faces(build_layout))

    mask = open_ground.spy_return
    cells = [(int(round(piece.y / result.spacing)), int(round(piece.x / result.spacing))) for piece in result.cut_faces]
    assert result.cut_faces
    assert np.any(mask)
    assert [] == [cell for cell in cells if mask[cell]]


def test_build_places_the_same_pieces_twice(build_layout: QuarryLayout) -> None:
    layout = with_cut_faces(build_layout)

    first = build(layout).cut_faces

    assert first
    assert first == build(layout).cut_faces


def test_build_places_no_pieces_without_a_cut_faces_section(build_layout: QuarryLayout) -> None:
    assert () == build(build_layout).cut_faces


def with_walls(layout: QuarryLayout) -> QuarryLayout:
    return dataclasses.replace(layout, cut_faces=CutFaces(**CUT_FACE_VALUES, **CUT_FACE_WALL_VALUES))


def test_build_stands_toe_walls_off_every_ramp_scree_and_climb(
    build_layout: QuarryLayout, mocker: pytest_mock.MockerFixture
) -> None:
    open_ground = mocker.spy(QuarryBuilder, "open_ground")

    result = build(with_walls(build_layout))

    mask = open_ground.spy_return
    cells = [(int(round(wall.y / result.spacing)), int(round(wall.x / result.spacing))) for wall in result.toe_walls]
    assert result.toe_walls
    assert [] == [cell for cell in cells if mask[cell]]


def test_build_leaves_the_pieces_alone_when_it_adds_toe_walls(build_layout: QuarryLayout) -> None:
    assert build(with_walls(build_layout)).cut_faces == build(with_cut_faces(build_layout)).cut_faces


def test_build_stands_no_toe_walls_without_a_wall_height(build_layout: QuarryLayout) -> None:
    assert () == build(with_cut_faces(build_layout)).toe_walls
