import numpy as np
import pytest

from quarrygen.constants import HEIGHT_GRID_SPACING, LOWER_FACE_INDEX, UPPER_FACE_INDEX
from quarrygen.services.climbs.climb_lane import ClimbLaneGeometry
from quarrygen.services.climbs.climb_lanes import climb_lanes
from quarrygen.services.features.feature import FeatureResult
from quarrygen.services.geometry.arrays import BoolArray
from quarrygen.services.geometry.grid import vertex_grid
from quarrygen.services.layout.quarry_layout import QuarryLayout
from quarrygen.services.profile.pit_height_field import PitHeightField
from quarrygen.services.roads.road_network import RoadNetwork, heights_with_roads, road_areas
from tests.constants.build import LANE_TOE_TOLERANCE
from tests.constants.features import FEATURE_AREA_NAMES
from tests.constants.terrain import HEIGHT_TOLERANCE


def area_masks(featured: FeatureResult) -> dict[str, BoolArray]:
    return {area.name: area.mask for area in featured.areas}


def test_climb_lanes_survey_one_lane_per_layout_lane_with_a_section_per_face(
    build_lanes: dict[str, ClimbLaneGeometry],
) -> None:
    assert {"main_climb": [UPPER_FACE_INDEX, LOWER_FACE_INDEX], "short_climb": [LOWER_FACE_INDEX]} == {
        name: [face.face for face in lane.lane.faces] for name, lane in build_lanes.items()
    }
    assert {"main_climb": 2, "short_climb": 1} == {name: len(lane.sections) for name, lane in build_lanes.items()}


def test_climb_lanes_put_each_section_between_its_face_top_and_bottom_heights(
    build_lanes: dict[str, ClimbLaneGeometry], build_terrain: PitHeightField
) -> None:
    for lane in build_lanes.values():
        for face, section in zip(lane.lane.faces, lane.sections, strict=True):
            assert build_terrain.face_bottom(face.face) == section.bottom_height
            assert section.top_height > section.bottom_height
            assert section.foot - section.top == pytest.approx(
                (section.top_height - section.bottom_height) / lane.lane.grade
            )


def test_climb_lanes_put_the_foot_the_foot_offset_past_the_toe(
    build_lanes: dict[str, ClimbLaneGeometry], build_terrain: PitHeightField
) -> None:
    for lane in build_lanes.values():
        for face, section in zip(lane.lane.faces, lane.sections, strict=True):
            toe = lane.line.points(np.array([section.foot - face.foot_offset]))

            assert float(face.face * 2 + 1) == pytest.approx(
                float(build_terrain.terrace_coordinate(toe)[0]), abs=LANE_TOE_TOLERANCE
            )


def test_climb_lanes_are_deterministic(build_layout: QuarryLayout, build_lanes: dict[str, ClimbLaneGeometry]) -> None:
    again = {lane.lane.name: lane for lane in climb_lanes(build_layout)}

    assert {name: lane.sections for name, lane in build_lanes.items()} == {
        name: lane.sections for name, lane in again.items()
    }


def test_quarry_heights_put_the_climb_lanes_after_the_start_pad_and_before_the_safety_berm(
    build_featured: FeatureResult,
) -> None:
    names = [area.name for area in build_featured.areas]
    after_pad = FEATURE_AREA_NAMES.index("start_pad") + 1
    expected = [*FEATURE_AREA_NAMES[:after_pad], "main_climb", "short_climb", *FEATURE_AREA_NAMES[after_pad:]]

    assert expected == names[-len(expected) :]


def test_quarry_heights_climb_lanes_leave_the_road_heights_unchanged(
    build_layout: QuarryLayout, build_network: RoadNetwork, build_featured: FeatureResult
) -> None:
    carved = heights_with_roads(build_layout, HEIGHT_GRID_SPACING, build_network)
    roads = np.any([area.mask for area in road_areas(build_network, carved.shape, HEIGHT_GRID_SPACING)], axis=0)

    assert float(np.max(np.abs(build_featured.heights - carved)[roads])) <= HEIGHT_TOLERANCE


def test_climb_lanes_cover_both_faces_of_the_main_climb(
    build_featured: FeatureResult, build_terrain: PitHeightField, build_layout: QuarryLayout
) -> None:
    size = build_layout.map_size
    coordinates = build_terrain.terrace_coordinate(vertex_grid(size.width, size.depth, HEIGHT_GRID_SPACING))
    lane = area_masks(build_featured)["main_climb"]

    assert [True, True, True] == [
        bool(np.any(lane & (coordinates >= 0.0) & (coordinates < 1.0))),
        bool(np.any(lane & (coordinates >= 2.0) & (coordinates < 3.0))),
        bool(np.any(lane & (coordinates >= 3.0))),
    ]
