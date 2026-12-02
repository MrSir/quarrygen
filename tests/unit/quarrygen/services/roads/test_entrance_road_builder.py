import numpy as np
import pytest_mock

from quarrygen.services.layout.quarry_layout import Roads
from quarrygen.services.roads.entrance_road_builder import EntranceRoadBuilder

ENTRANCE_ROAD_BUILDER = "quarrygen.services.roads.entrance_road_builder"
JUNCTION = (260.0, 132.0)


def test_build_runs_through_the_layout_points_to_the_nearest_point_on_the_rim_road(
    roads: Roads,
    mocker: pytest_mock.MockerFixture,
) -> None:
    paths = mocker.MagicMock()
    rim_road = mocker.MagicMock()
    rim_road.point_at.return_value = np.asarray(JUNCTION)

    road = EntranceRoadBuilder(roads, mocker.MagicMock(), paths).build(rim_road)

    np.testing.assert_allclose(roads.entrance_road.points[-1], rim_road.nearest_station.call_args.args[0])
    rim_road.point_at.assert_called_once_with(rim_road.nearest_station.return_value)
    np.testing.assert_allclose([*roads.entrance_road.points, JUNCTION], paths.polyline.call_args.args[0])
    assert paths.polyline.return_value is road.centreline


def test_build_follows_the_terrain_on_an_open_road(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    rule_class = mocker.patch(f"{ENTRANCE_ROAD_BUILDER}.FollowTerrain")
    terrain = mocker.MagicMock()
    rim_road = mocker.MagicMock()
    rim_road.point_at.return_value = np.asarray(JUNCTION)

    road = EntranceRoadBuilder(roads, terrain, mocker.MagicMock()).build(rim_road)

    rule_class.assert_called_once_with(terrain, roads.smoothing_length, closed=False)
    assert rule_class.return_value is road.height_rule


def test_build_name_surface_and_width(roads: Roads, mocker: pytest_mock.MockerFixture) -> None:
    rim_road = mocker.MagicMock()
    rim_road.point_at.return_value = np.asarray(JUNCTION)

    road = EntranceRoadBuilder(roads, mocker.MagicMock(), mocker.MagicMock()).build(rim_road)

    assert ("entrance_road", roads.surfaces.road, roads.entrance_road.width) == (road.name, road.surface, road.width)
