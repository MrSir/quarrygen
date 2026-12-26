import dataclasses
import math
import random

import numpy as np
import pytest
import pytest_mock

from quarrygen.services.faces.face_lines import FaceLine
from quarrygen.services.faces.face_placement import BlockedGround, FacePiecePlacer, FacePlacement, FaceSlot, FaceWall
from quarrygen.services.geometry.arrays import BoolArray
from quarrygen.services.geometry.grid_sampler import GridSampler
from quarrygen.services.layout.quarry_layout import CutFaces, FacePiece
from tests.constants.cut_faces import (
    CUT_FACE_BLOCKED_DEGREES,
    CUT_FACE_CIRCLE_CENTRE,
    CUT_FACE_CIRCLE_GRID_SIZE,
    CUT_FACE_CIRCLE_RISE,
    CUT_FACE_CIRCLE_TOE_RADIUS,
    CUT_FACE_PICK_SEEDS,
    CUT_FACE_PICKS,
    CUT_FACE_SHARE_TOLERANCE,
    CUT_FACE_TIGHT_RADIUS,
    CUT_FACE_WALL_VALUES,
    CUT_FACE_WEIGHT_MAGNITUDES,
    CUT_FACE_WEIGHTS,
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

    assert placer.piece_name(turn, random.Random(1)) in [piece.name for piece in cut_faces.straight_pieces]


@pytest.mark.parametrize(("edge", "expected"), [(100, (0.0, 1.0)), (50, (-2.5, 0.5)), (0, (0.0, 0.0))])
def test_support_trims_the_side_that_hovers(edge: int, expected: tuple[float, float], cut_faces: CutFaces) -> None:
    heights = np.zeros((101, 101))
    heights[:, edge + 1 if edge else 0 :] = -20.0
    placer = FacePiecePlacer(cut_faces, BlockedGround(clear_mask(), 1.0), GridSampler(heights, 1.0))
    slot = FaceSlot(np.array([50.0, 50.0]), np.array([0.0, -1.0]), np.array([1.0, 0.0]), 0.0, 9.0, 6.0, 0.0, 0.0)

    shift, share = placer.support(slot, np.array([50.0, 50.0, 0.0]), np.array([0.0, 1.0, 0.0]), 5.0)

    assert expected == pytest.approx((shift, share))


def walled(faces: CutFaces) -> CutFaces:
    return dataclasses.replace(faces, **CUT_FACE_WALL_VALUES)


def walls(faces: CutFaces, line: FaceLine, ground: GridSampler, mask: BoolArray) -> tuple[FaceWall, ...]:
    return FacePiecePlacer(walled(faces), BlockedGround(mask, 1.0), ground).walls(line)


def covered_by(wall: FaceWall) -> list[tuple[int, int]]:
    yaw = math.radians(wall.yaw_degrees)
    inward = np.array([math.cos(yaw), math.sin(yaw)])
    along = np.array([inward[1], -inward[0]])
    centre = np.array([wall.x, wall.y])
    return [
        (int(round(point[1])), int(round(point[0])))
        for across in np.linspace(-wall.size[1] / 2.0, wall.size[1] / 2.0, 11)
        for point in [centre + along * across]
    ]


def wall_slot(standoff: float) -> FaceSlot:
    return FaceSlot(np.array([50.0, 50.0]), np.array([0.0, -1.0]), np.array([1.0, 0.0]), 3.0, 9.0, 6.0, 0.0, standoff)


def wall_placer(faces: CutFaces, mask: BoolArray) -> FacePiecePlacer:
    return FacePiecePlacer(walled(faces), BlockedGround(mask, 1.0), GridSampler(np.full((101, 101), 3.0), 1.0))


def test_walls_stands_none_without_a_wall_height(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    placer = FacePiecePlacer(cut_faces, BlockedGround(clear_mask(), 1.0), face_ground)

    assert () == placer.walls(face_line)


def test_walls_stands_one_upright_wall_at_the_toe_of_every_span(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    height, standoff = CUT_FACE_WALL_VALUES["toe_wall_height"], CUT_FACE_WALL_VALUES["toe_wall_standoff"]
    count = math.ceil(face_line.length() / (cut_faces.piece_width - cut_faces.overlap))
    chord_radius = CUT_FACE_CIRCLE_TOE_RADIUS * math.cos(cut_faces.piece_width / 2.0 / CUT_FACE_CIRCLE_TOE_RADIUS)
    front_radius = chord_radius - cut_faces.toe_standoff - standoff

    result = walls(cut_faces, face_line, face_ground, clear_mask())

    assert count == len(result)
    for wall in result:
        offset = np.array([wall.x, wall.y]) - CUT_FACE_CIRCLE_CENTRE
        thickness, width, size_height = wall.size
        assert np.linalg.norm(offset) - thickness / 2.0 == pytest.approx(front_radius, abs=0.01)
        assert width == pytest.approx(cut_faces.piece_width)
        assert (wall.z - size_height / 2.0, wall.z + size_height / 2.0) == pytest.approx((-1.0, height))
        facing = math.degrees(math.atan2(-offset[1], -offset[0]))
        assert (wall.yaw_degrees - facing + 180.0) % 360.0 - 180.0 == pytest.approx(
            0.0, abs=CUT_FACE_YAW_TOLERANCE_DEGREES
        )


def test_walls_leaves_out_the_walls_whose_foot_is_blocked(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    mask = sector_mask(88.0, 89.4)

    result = walls(cut_faces, face_line, face_ground, mask)

    assert 0 < len(result) < len(walls(cut_faces, face_line, face_ground, clear_mask()))
    assert not any(mask[cell] for wall in result for cell in covered_by(wall))


def test_walls_stands_none_on_a_span_above_a_ramp(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    mask = sector_mask(92.0, 92.5)
    placer = FacePiecePlacer(walled(cut_faces), BlockedGround(mask, 1.0), face_ground)
    spans = placer.line_spans(face_line)
    at_the_toe = [span for span in spans if span.standoff == cut_faces.toe_standoff]

    result = placer.walls(face_line)

    assert len(at_the_toe) < len(spans)
    assert len(result) == len(at_the_toe)


def test_walls_keeps_the_toe_walls_under_a_ramp_high_up_the_face(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    result = walls(cut_faces, face_line, face_ground, sector_mask(94.5, 95.0))

    assert result
    assert len(result) == len(walls(cut_faces, face_line, face_ground, clear_mask()))


def test_walls_is_identical_for_the_same_line(
    cut_faces: CutFaces, face_line: FaceLine, face_ground: GridSampler
) -> None:
    first = walls(cut_faces, face_line, face_ground, clear_mask())

    assert first
    assert first == walls(cut_faces, face_line, face_ground, clear_mask())


def test_wall_follows_the_side_the_piece_is_trimmed_to(cut_faces: CutFaces, mocker: pytest_mock.MockerFixture) -> None:
    placer = wall_placer(cut_faces, clear_mask())
    mocker.patch.object(placer, "support", return_value=(-2.5, 0.5))

    wall = placer.wall(wall_slot(cut_faces.toe_standoff))

    assert wall is not None
    assert (wall.x, wall.y, wall.z) == pytest.approx((47.5, 49.25, 3.25))
    assert wall.size == pytest.approx((0.5, 5.0, 2.5))
    assert wall.yaw_degrees == pytest.approx(-90.0)


def test_wall_is_none_under_a_bottom_raised_off_the_toe(cut_faces: CutFaces) -> None:
    assert wall_placer(cut_faces, clear_mask()).wall(wall_slot(-cut_faces.bottom_setback)) is None


def test_wall_is_none_where_no_piece_is_held(cut_faces: CutFaces, mocker: pytest_mock.MockerFixture) -> None:
    placer = wall_placer(cut_faces, clear_mask())
    mocker.patch.object(placer, "support", return_value=(0.0, 0.0))

    assert placer.wall(wall_slot(cut_faces.toe_standoff)) is None


@pytest.mark.parametrize(("row", "blocked"), [(48, True), (50, True), (46, False), (53, False)])
def test_wall_blocked_looks_around_where_the_wall_stands(row: int, blocked: bool, cut_faces: CutFaces) -> None:
    mask = clear_mask()
    mask[row, 50] = True

    assert blocked == wall_placer(cut_faces, mask).wall_blocked(wall_slot(cut_faces.toe_standoff))


def picks(cut_faces: CutFaces, ground: GridSampler, weights: tuple[float, ...], seed: int) -> list[str]:
    pieces = tuple(FacePiece(f"Face{index}", weight) for index, weight in enumerate(weights))
    placer = FacePiecePlacer(
        dataclasses.replace(cut_faces, straight_pieces=pieces), BlockedGround(clear_mask(), 1.0), ground
    )
    generator = random.Random(seed)
    return [placer.piece_name(0.0, generator) for _ in range(CUT_FACE_PICKS)]


def assert_shares(names: list[str], weights: tuple[float, ...]) -> None:
    largest = max(weights)
    total = sum(weight / largest for weight in weights)
    for index, weight in enumerate(weights):
        share = names.count(f"Face{index}") / len(names)
        assert share == pytest.approx(weight / largest / total, abs=CUT_FACE_SHARE_TOLERANCE)


@pytest.mark.parametrize("seed", range(CUT_FACE_PICK_SEEDS))
def test_piece_name_picks_each_straight_piece_by_its_weight(
    seed: int, cut_faces: CutFaces, face_ground: GridSampler
) -> None:
    assert_shares(picks(cut_faces, face_ground, CUT_FACE_WEIGHTS, seed), CUT_FACE_WEIGHTS)


@pytest.mark.parametrize("magnitude", CUT_FACE_WEIGHT_MAGNITUDES)
def test_piece_name_keeps_the_shares_at_any_weight_magnitude(
    magnitude: float, cut_faces: CutFaces, face_ground: GridSampler
) -> None:
    weights = (magnitude, magnitude)

    assert_shares(picks(cut_faces, face_ground, weights, 1), weights)


def test_piece_name_gives_the_same_sequence_for_the_same_seed(cut_faces: CutFaces, face_ground: GridSampler) -> None:
    first = picks(cut_faces, face_ground, CUT_FACE_WEIGHTS, 7)

    assert first == picks(cut_faces, face_ground, CUT_FACE_WEIGHTS, 7)
    assert first != picks(cut_faces, face_ground, CUT_FACE_WEIGHTS, 8)
