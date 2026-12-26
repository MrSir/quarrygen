# Layout File

One JSON file describes one quarry. It is the source of truth: every number that describes that quarry (outline points, bench heights, widths, grades, positions, surface names) is in the file. quarrygen itself holds only generic values, such as sample spacings, tolerances and the format version.

This page covers the conventions and the overall structure. Every field is listed in [Layout Parameters](Layout-Parameters).

## Conventions

| Thing | Convention |
|---|---|
| Units | Metres for lengths, positions and heights. Slopes and grades are rise over run (`0.1` is 10 %, `1.0` is 45°). |
| Origin | The map's south-west corner. x points east, y points north, heights are up. |
| Points | `[x, y]` pairs in metres. Every outline point must be inside the map. |
| Angles | Degrees counter-clockwise from east (+x). An angle that picks a place on the pit wall (`angle_degrees`, `start_angle_degrees`) is measured round the outline's centroid, and picks the outline point nearest that direction. |
| Anchor yaw | Degrees counter-clockwise from east, in the [Build File](Build-File). An engine with another convention (Unreal measures yaw clockwise from +X) converts it. |
| Faces | `"upper"` is the face from the rim down to the shelf. `"lower"` is the face from the shelf down to the floor. |
| Directions | `"clockwise"` or `"counterclockwise"`, seen from above. |
| Names | Area, lane, heap, course, viewpoint and anchor names are free text. They end up in the build file, so pick names your game code can use. Names in one list must be unique. |
| Surfaces | Plain names, such as `"Dirt"`. Every surface the file uses must be listed in `surfaces.names`. quarrygen attaches no meaning to them. |

The file is strict JSON: no comments and no trailing commas. Whole numbers may be written as `12` or `12.0`. A `true` or `false` is never accepted as a number.

## Structure

```json
{
  "format_version": 2,
  "map": { "size": [500.0, 500.0] },
  "outline": { "points": [[350.0, 250.0], [342.4, 288.3], ...] },
  "terrace": { ... },
  "hillside": { ... },
  "edge_noise": { ... },
  "roads": { ... },
  "features": { ... },
  "climbs": { ... },
  "surfaces": { ... },
  "forest": { ... },
  "anchors": { ... }
}
```

## Sections

`format_version`, `map` and `outline` are always required. The other sections are optional when the file is read, but each stage of the build needs the sections above it:

| Section | What it adds | Needs |
|---|---|---|
| `map`, `outline` | The map size, and the pit's top rim as a closed spline through the points | |
| `terrace` | The bare pit's heights: ground, upper face, level shelf, lower face, flat floor | `outline` |
| `hillside` | Tilts the ground and the rim uphill in one direction. Missing means flat. | `terrace` |
| `edge_noise` | Seeded noise on the pit's edges and faces. Missing means no noise. | `terrace` |
| `roads` | Rim road, entrance road, shelf loop, entrance and floor ramps and their links, carved in | `terrace` |
| `features` | Safety berms, lobe hollow, scree collapse, spoil heaps, start pad, outer berm | `terrace`, `roads` |
| `climbs` | Straight climb lanes up one or both faces at a set grade. They are shaped as part of the features stage. | `terrace`, `roads`, `features` |
| `surfaces` | The list of surface names, and the default surface for each terrace zone | everything above |
| `forest` | Forest mask clearances, the forest trail and the viewpoints | `roads`, `features` |
| `anchors` | Climb and course anchors, pick-up, entrance, benchmark route | everything above |

`quarrygen build` needs every section. The [Python API](Python-API) can run the earlier stages on their own, for example `heights(layout)` with only `terrace`.

A missing section that a stage needs is reported as `error: layout.<section>: missing`.

## Format version

`format_version` is a whole number. quarrygen accepts any version from 1 up to the version it supports (currently 2) and rejects a newer one:

```
error: layout.format_version: format version 3 is newer than this quarrygen supports (2); update quarrygen
```

The version is raised only when the format changes incompatibly. Adding an optional section doesn't raise it. Version 2 made `cut_faces.straight_pieces` a list of `{"name", "weight"}`.

## Validation

quarrygen checks the whole file when it reads it, before any build work starts. Errors name the exact field path, starting at `layout`:

```
error: layout.features.lobe_hollow.water_radius: must be less than radius (15.0), is 16.0
error: layout.outline.points[3]: repeats the next point
error: layout.climbs.lanes[1].grade: must be greater than 0.0 and less than 1.0, is 1.2
```

Some checks need the build itself, so they happen later:

- A surface that isn't in `surfaces.names` is reported when the surface map is built.
- A spoil heap, path or anchor named in `anchors` that doesn't exist is reported when the anchors are built.
- A climb or course start on steep ground is reported after the anchors are placed.
- A ramp that doesn't fit along the wall is reported when the roads are laid out.

See [Troubleshooting](Troubleshooting) for every message.

## Reading and writing from Python

```python
from quarrygen.services.layout.layout_file import load_layout, save_layout

layout = load_layout("quarry_layout.json")
save_layout(layout, "copy.json")
```

`load_layout` returns a frozen `QuarryLayout` dataclass. `save_layout` writes every section the layout holds, with a two-space indent. See [Python API](Python-API).

## What belongs in the layout file

Every value that describes *this* quarry. If two quarries could reasonably want different values, it belongs in the layout file, not in quarrygen's `constants.py`. A game keeps its layout file in its own repository; quarrygen never stores one, apart from the small test fixtures in `tests/fixtures/`.
