# Python API

Everything the CLI does is available from Python, and each stage of the build can be run on its own. Import by full package path. All grids are NumPy arrays with shape `(rows, columns)`, row 0 at y = 0. `spacing` is metres between vertices and defaults to 1.0 everywhere.

## Layout

`quarrygen.services.layout.layout_file`

| Name | Does |
|---|---|
| `load_layout(path) -> QuarryLayout` | Reads and checks a layout file. Raises `LayoutFormatError` (a `ValueError`) on any problem, with `field_path` set to the field. |
| `save_layout(layout, path)` | Writes a layout back to JSON, with a two-space indent. |
| `LayoutReader().read(data)` | Checks an already-parsed JSON object and returns a `QuarryLayout`. |
| `LayoutWriter().write(layout)` | Turns a `QuarryLayout` back into a JSON-ready dict. |

`QuarryLayout` and its sections are frozen dataclasses in `quarrygen.services.layout.quarry_layout` (the wall sections in `wall_layout`). Optional sections are `None` when they are missing. Use `dataclasses.replace` to change a value and build again:

```python
from dataclasses import replace

from quarrygen.services.build.quarry_build import build
from quarrygen.services.layout.layout_file import load_layout

layout = load_layout("quarry_layout.json")
steeper = replace(layout, terrace=replace(layout.terrace, face_slope=1.8))
result = build(steeper)
```

## Whole build

| Name | Does |
|---|---|
| `quarrygen.services.build.quarry_build.build(layout, spacing=1.0) -> QuarryBuild` | Runs every stage. Needs every layout section. The same layout always gives the same build. |
| `quarrygen.services.build.build_file.to_json(build, path)` | Writes the [Build File](Build-File). |
| `quarrygen.services.build.build_file.load_build(path) -> QuarryBuild` | Reads a build file back. Raises `ValueError` for a newer format version. |

`QuarryBuild` fields:

| Field | Type |
|---|---|
| `spacing` | `float` |
| `heights` | float grid |
| `surfaces` | `SurfaceGrid` with `names` (tuple) and `indices` (`uint8` grid); `name_grid()` gives a grid of names |
| `forest_mask` | `uint8` grid of 0 and 1 |
| `anchors` | tuple of `Anchor(name, x, y, z, yaw_degrees)` |
| `benchmark_route` | tuple of `Anchor` |
| `trail` | `(n, 3)` array of x, y, z |
| `fences` | tuple of `FenceLine(name, points)`, `points` an `(n, 3)` array |

## Stages

Each stage needs only the layout sections it uses. See [Layout File](Layout-File#sections).

### Outline

| Name | Does |
|---|---|
| `quarrygen.services.outline.outline_sampler.sample_outline(points, spacing=1.0)` | Samples the closed spline through `points` into an `(n + 1, 2)` polyline whose last vertex repeats the first. |
| `quarrygen.services.outline.signed_distance.signed_distance(points, polyline)` | The signed distance from any `(..., 2)` array of points to the polyline, negative inside. |
| `quarrygen.services.outline.signed_distance.SignedDistanceField(polyline)` | Keeps one polyline for many `evaluate(points)` calls. |

### Bare pit (`terrace`, optional `hillside` and `edge_noise`)

| Name | Does |
|---|---|
| `quarrygen.services.profile.pit_height_field.heights(layout, spacing=1.0)` | The bare pit heights for the whole map. |
| `quarrygen.services.profile.pit_height_field.pit_height_field(layout)` | The `PitHeightField`, which evaluates any `(..., 2)` array of points: `evaluate` (heights), `terrace_coordinate`, plus `pit_centre`, `shelf_height` and `floor_height`. |
| `quarrygen.services.profile.terrace_profile.terrace_height(distance, shelf_widths, (upper, lower), face_slope, face_rounding)` | The bare profile from signed distance to height above the floor. See [Terrace Profile](Terrace-Profile). |

### Roads (adds `roads`)

`quarrygen.services.roads.road_network`

| Name | Does |
|---|---|
| `road_network(layout) -> RoadNetwork` | Lays out every road. `RoadNetwork` has `rim_road`, `entrance_road`, `shelf_loop`, and `ramps()`, `links()`, `carve_order()`, `surface_order()`, `junctions()`. |
| `heights_with_roads(layout, spacing=1.0, network=None)` | The bare pit heights with every road carved in. Lays out the network itself when `network` is `None`. |
| `road_areas(network, shape, spacing=1.0)` | Each road's footprint as a `SurfaceArea(name, surface, mask)`, roads first and ramps last. |

Each `Road` has a `name`, `surface`, `centreline` (an `(n, 2)` array), `width`, `heights()` along its centreline, `length()`, `is_closed()`, `point_at(station)` and `height_at(station)`.

`RoadCarver(crossfall, shoulder).carve(heights, road, protected)` carves one road and leaves the cells in `protected` alone outside its own footprint, and grades its batters to meet them.

### Features and climb lanes (adds `features`, optional `climbs`)

`quarrygen.services.features.features`

| Name | Does |
|---|---|
| `quarry_heights(layout, spacing=1.0) -> FeatureResult` | Runs the pit, the roads and the features. `FeatureResult` has `heights` (final heights) and `areas` (road areas, then feature areas). |
| `apply(heights, layout, areas=None, spacing=1.0) -> FeatureResult` | Adds the features to already carved heights. Uses `areas` as the road areas for the berm gaps, or lays the roads out itself when `areas` is `None`. Returns only the feature areas. |

`quarrygen.services.climbs.climb_lanes.climb_lanes(layout)` surveys every lane into a `ClimbLaneGeometry`: its line, and per face a `LaneSection` with the run-out start, top and foot stations along the line. `ClimbLaneFeature` applies one lane to a height grid.

### Surfaces, forest and anchors

| Name | Does |
|---|---|
| `quarrygen.services.surfaces.surface_map.surface_map(layout, coordinates, areas) -> SurfaceGrid` | Paints the zones from a terrace coordinate grid, then each area in `areas`, in order. |
| `quarrygen.services.forest.forest_mask.ForestPathBuilder` | Lays out the trail and the viewpoints as `ForestPaths`. |
| `quarrygen.services.forest.forest_mask.ForestMask.evaluate(signed_distances, blocked, paths)` | The forest mask as a 0/1 `uint8` grid. |
| `quarrygen.services.anchors.anchor.Anchor` | `Anchor(name, x, y, z, yaw_degrees)`. |
| `quarrygen.services.anchors.anchor.AnchorPlacer(heights, spacing)` | Places anchors on a height grid (`place`), and measures the ground slope at a point (`slope`). |
| `quarrygen.services.anchors.area_anchors` | `ClimbAnchors`, `CourseAnchors`, `PickUpAnchors`, `EntranceAnchorBuilder`, `ViewpointAnchors`, `StartSlopeCheck`. |
| `quarrygen.services.anchors.benchmark_route.BenchmarkRouteBuilder` | Builds the benchmark route from named paths and anchors. |

These classes are wired together by `QuarryBuilder` in `quarrygen.services.build.quarry_build`. Read `QuarryBuilder.build` to see how; calling `build(layout)` is simpler unless you need one piece on its own.

## Examples

Bare pit heights at 2 m spacing:

```python
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.profile.pit_height_field import heights

grid = heights(load_layout("quarry_layout.json"), spacing=2.0)
print(grid.shape, grid.min(), grid.max())
```

How much of the map each surface covers:

```python
import numpy as np

from quarrygen.services.build.build_file import load_build

build = load_build("quarry_build.json")
counts = np.bincount(build.surfaces.indices.ravel(), minlength=len(build.surfaces.names))
for name, count in zip(build.surfaces.names, counts):
    print(f"{name:12} {count:8} m2")
```

Ground slope at every anchor whose name ends in `_start`:

```python
from quarrygen.services.anchors.anchor import AnchorPlacer
from quarrygen.services.build.build_file import load_build

build = load_build("quarry_build.json")
placer = AnchorPlacer(build.heights, build.spacing)
for anchor in build.anchors:
    if anchor.name.endswith("_start"):
        print(anchor.name, round(placer.slope((anchor.x, anchor.y)), 3))
```

## Errors

| Exception | Raised for |
|---|---|
| `LayoutFormatError` (subclass of `ValueError`) | Any problem with a layout field, a missing section, an unknown surface, heap, path or anchor name. `str(error)` is `<field path>: <problem>`. |
| `ValueError` | A build check that failed (a steep start, a ramp that doesn't fit), or a build file with a newer format version. |
| `OSError` | A file that can't be read or written. |
| `json.JSONDecodeError` | Only from `load_build`. `load_layout` turns invalid JSON into a `LayoutFormatError`. |
