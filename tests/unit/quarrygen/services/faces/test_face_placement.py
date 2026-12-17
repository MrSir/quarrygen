import dataclasses
import math
import random

import numpy as np
import pytest

from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.faces.face_placement import BlockedGround, FacePiecePlacer, FacePlacement, FaceSlot
from quarrygen.services.geometry.arrays import BoolArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import CutFaces
from tests.constants import (
    CUT_FACE_BLOCKED_DEGREES,
    CUT_FACE_CIRCLE_CENTRE,
    CUT_FACE_CIRCLE_GRID_SIZE,
    CUT_FACE_CIRCLE_RISE,
    CUT_FACE_TIGHT_RADIUS,
    CUT_FACE_YAW_TOLERANCE_DEGREES,
)
from tests.unit.quarrygen.services.faces.conftest import circle_face_line, circle_radii


def clear_mask() -> BoolArray:
    return np.zeros((CUT_FACE_CIRCLE_GRID_SIZE, CUT_FACE_CIRCLE_GRID_SIZE), dtype=np.bool_)


def sector_mask(inner: float, outer: float) -> BoolArray:
    rows, columns = np.mgrid[0:CUT_FACE_CIRCLE_GRID_SIZE, 0:CUT_FACE_CIRCLE_GRID_SIZE]
    angles = np.degrees(np.arctan2(rows - CUT_FACE_CIRCLE_CENTRE[1], columns - CUT_FACE_CIRCLE_CENTRE[0]))
    radii = circle_radii()
    return np.asarray((angles >= 0.0) & (angles <= CUT_FACE_BLOCKED_DEGREES) & (radii >= inner) & (radii <= outer))


def place(faces: CutFaces, line: FaceLine, ground: GridSampler, mask: BoolArray) -> tuple[FacePlacement, ...]:
    return FacePiecePlacer(faces, BlockedGround(mask, 1.0), ground).place(line, 0)


def covered_cells(faces: CutFaces, placement: FacePlacement) -> list[tuple[int, int]]:
    yaw = math.radians(placement.yaw_degrees)
    inward = np.array([math.cos(yaw), math.sin(yaw)])
    along = np.array([inward[1], -inward[0]])
    half = placement.scale[0] * faces.piece_width / 2.0
    run = placement.scale[2] * faces.piece_height * math.sin(math.radians(placement.pitch_degrees))
    base = np.array([placement.x, placement.y])
    return [
        (int(round(point[1])), int(round(point[0])))
        for point in (
            base + along * side - inward * reach
            for side in np.linspace(-half, half, 21)
            for reach in np.linspace(0.0, run, 21)
        )
    ]


def bearings(placements: tuple[FacePlacement, ...]) -> list[float]:
    return [
        math.degrees(math.atan2(piece.y - CUT_FACE_CIRCLE_CENTRE[1], piece.x - CUT_FACE_CIRCLE_CENTRE[0]))
        for piece in placements
    ]


def test_place_spaces_pieces_evenly_round_a_circle(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    placements = place(cut_faces, face_line, face_ground, clear_mask())

    count = math.ceil(face_line.length() / (cut_faces.piece_width - cut_faces.overlap))
    steps = np.diff(np.unwrap(np.radians(bearings(placements))))
    assert count == len(placements)
    np.testing.assert_allclose(np.degrees(steps), 360.0 / count, atol=CUT_FACE_YAW_TOLERANCE_DEGREES)


def test_place_turns_every_piece_to_face_the_circle_centre(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    placements = place(cut_faces, face_line, face_ground, clear_mask())

    errors = [
        (piece.yaw_degrees - bearing - 180.0 + 180.0) % 360.0 - 180.0
        for piece, bearing in zip(placements, bearings(placements), strict=True)
    ]
    assert placements
    np.testing.assert_allclose(errors, 0.0, atol=CUT_FACE_YAW_TOLERANCE_DEGREES)


def test_place_sinks_each_piece_below_the_toe(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    sunk = dataclasses.replace(cut_faces, sink=1.0)

    placements = place(sunk, face_line, face_ground, clear_mask())

    assert placements
    assert all(piece.z < 0.0 for piece in placements)


def test_place_stacks_tucked_pieces_up_a_face_taller_than_one_piece(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    short = dataclasses.replace(cut_faces, piece_height=3.5)

    placements = place(short, face_line, face_ground, clear_mask())

    count = math.ceil(face_line.length() / (cut_faces.piece_width - cut_faces.overlap))
    first, second = placements[0], placements[1]
    assert 3 * count == len(placements)
    assert second.z > first.z
    assert second.pitch_degrees < first.pitch_degrees


@pytest.mark.parametrize(("inner", "outer"), [(80.0, 105.0), (93.0, 94.0)])
def test_place_keeps_every_piece_off_blocked_ground(
    inner: float, outer: float, cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    mask = sector_mask(inner, outer)

    placements = place(cut_faces, face_line, face_ground, mask)

    assert placements
    assert placements != place(cut_faces, face_line, face_ground, clear_mask())
    assert not any(mask[cell] for piece in placements for cell in covered_cells(cut_faces, piece))


def test_place_splits_a_piece_round_ground_crossing_the_face(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    placements = place(cut_faces, face_line, face_ground, sector_mask(94.5, 95.0))

    inside = [
        piece
        for piece, bearing in zip(placements, bearings(placements), strict=True)
        if 5.0 < bearing < CUT_FACE_BLOCKED_DEGREES - 5.0
    ]
    assert inside
    assert all(piece.scale[2] < 0.9 for piece in inside)


def test_place_puts_nothing_on_a_face_no_higher_than_the_tuck(cut_faces: CutFaces, face_ground: GridSampler) -> None:
    line = circle_face_line(90.0, 96.0, cut_faces.tuck)

    assert () == place(cut_faces, line, face_ground, clear_mask())


def test_place_is_identical_for_the_same_seed_and_differs_for_another(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    jittered = dataclasses.replace(cut_faces, yaw_jitter_degrees=3.0, lean_jitter_degrees=2.0, scale_jitter=0.1)

    first = place(jittered, face_line, face_ground, clear_mask())

    assert first == place(jittered, face_line, face_ground, clear_mask())
    assert first != place(dataclasses.replace(jittered, seed=jittered.seed + 1), face_line, face_ground, clear_mask())


@pytest.mark.parametrize(
    ("toe_radius", "lip_radius", "corner"),
    [(CUT_FACE_TIGHT_RADIUS, CUT_FACE_TIGHT_RADIUS + 6.0, "in"), (CUT_FACE_TIGHT_RADIUS, 4.0, "out")],
)
def test_piece_name_takes_the_corner_that_follows_the_curve(
    toe_radius: float, lip_radius: float, corner: str, cut_faces: CutFaces, face_ground: GridSampler
) -> None:
    line = circle_face_line(toe_radius, lip_radius, CUT_FACE_CIRCLE_RISE)
    placer = FacePiecePlacer(cut_faces, BlockedGround(clear_mask(), 1.0), face_ground)

    name = placer.piece_name(placer.slot(line, 5.0).turn_degrees, random.Random(1))

    assert {"in": cut_faces.in_corner_piece, "out": cut_faces.out_corner_piece}[corner] == name


@pytest.mark.parametrize("turn", [0.0, 44.0, -44.0])
def test_piece_name_is_a_straight_piece_under_the_corner_threshold(
    turn: float, cut_faces: CutFaces, face_ground: GridSampler
) -> None:
    placer = FacePiecePlacer(cut_faces, BlockedGround(clear_mask(), 1.0), face_ground)

    assert placer.piece_name(turn, random.Random(1)) in cut_faces.straight_pieces


@pytest.mark.parametrize(("edge", "expected"), [(100, (0.0, 1.0)), (50, (-2.5, 0.5)), (0, (0.0, 0.0))])
def test_support_trims_the_side_that_hovers(edge: int, expected: tuple[float, float], cut_faces: CutFaces) -> None:
    heights = np.zeros((101, 101))
    heights[:, edge + 1 if edge else 0 :] = -20.0
    placer = FacePiecePlacer(cut_faces, BlockedGround(clear_mask(), 1.0), GridSampler(heights, 1.0))
    slot = FaceSlot(np.array([50.0, 50.0]), np.array([0.0, -1.0]), np.array([1.0, 0.0]), 0.0, 9.0, 6.0, 0.0, 0.0)

    shift, share = placer.support(slot, np.array([50.0, 50.0, 0.0]), np.array([0.0, 1.0, 0.0]), 5.0)

    assert expected == pytest.approx((shift, share))
