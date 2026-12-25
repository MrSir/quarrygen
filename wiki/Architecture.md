# Architecture

This page is for people who work on quarrygen itself. For using it, start at [Home](Home).

## Design goals

- **Pure core.** All generation logic is plain Python with NumPy. No `unreal`, no `bpy`, no engine at all. It runs in the Poetry environment (3.14) and stays 3.11 compatible for Unreal's bundled Python.
- **Thin CLI.** The `cli/` package parses arguments, calls services and prints errors. It holds no logic.
- **One shape, many offsets.** Every level of the pit is a function of the signed distance to one outline, so the rim, the shelf, the faces and their noise always agree.
- **Deterministic.** The same layout always gives the same build, byte for byte. Noise is hash-based and seeded from the layout.
- **Generic.** No game-specific numbers or paths. Generic constants live in `constants.py`. Every number that describes one quarry lives in that game's layout file.

## Layout

```
src/quarrygen/
  cli/
    app.py                  Typer app: outline, build
  constants.py              every shared generic constant, defined once
  units.py                  unit conversions
  services/                 pure-Python core
    geometry/               arrays (type aliases), grid, polyline, polygon, segments, falloff,
                            tiles, polyline_distance, mask_distance, grid_sampler
    layout/                 QuarryLayout dataclasses, LayoutReader/Writer, LayoutFields,
                            one <name>_section.py reader/writer per section
    outline/                closed centripetal Catmull-Rom spline, sampler, signed distance, outline report
    profile/                terrace profile, rounded ramp, shelf width, hillside plane, value noise,
                            PitHeightField
    roads/                  Road, height rules, normal lines, ring roads, entrance road, ramps and links,
                            RoadCarver, RoadFootprint, RoadNetwork
    features/               Feature protocol, FeatureSetBuilder, one module per feature
    climbs/                 ClimbLane geometry, LaneSection, ClimbLaneFeature
    surfaces/               SurfaceZoneMap, SurfaceMapBuilder, SurfaceGrid
    forest/                 trail and viewpoint builders, ForestMask
    anchors/                Anchor, AnchorPlacer, area anchor builders, StartSlopeCheck, benchmark route
    build/                  QuarryBuilder (wires every stage), QuarryBuild, build file reader/writer
tests/
  constants/                test-only constants, one module per topic
  conftest.py               shared fixtures
  fixtures/                 small fixture layouts
  feature_survey.py, road_survey.py, signed_distance_reference.py
                            measuring helpers used by the tests
  unit/quarrygen/           mirrors src/quarrygen
  integration/quarrygen/    mirrors src/quarrygen
```

## Dependency direction

```
cli ──► services ──► constants, units
```

- `services/` imports only from `services/`, `constants` and `units`, and from NumPy and the standard library. Never from `cli/`.
- Within `services/`, later stages import earlier ones: `build` uses everything; `anchors`, `forest` and `surfaces` use `roads`, `features` and `climbs`; `features` uses `roads`, `climbs` and `profile`; everything uses `geometry` and `layout`.
- `cli/` imports from `services/` and `constants`. Typer is used only here.

## Object design

The code follows a few consistent patterns:

- **Immutable data.** The layout, roads, areas, anchors and build results are frozen dataclasses. Grids are NumPy arrays that stages copy rather than change in place.
- **Small classes with one job**, for example `RoundedRamp`, `ShelfWidthProfile`, `StartSlopeCheck`, `RoadFootprint`.
- **Constructor injection.** Collaborators are passed into `__init__`. A module-level function wires the defaults for the common case:

  ```python
  def build(layout: QuarryLayout, spacing: float = HEIGHT_GRID_SPACING) -> QuarryBuild:
      terrain = pit_height_field(layout)
      lines = NormalLines(sample_outline(layout.outline))
      top_edge = FaceTopEdge(terrain, terrain.pit_centre, lines, NormalLineSearch(lines), RoadPaths(lines))
      return QuarryBuilder(layout, terrain, top_edge, spacing).build()
  ```

- **Protocols for strategies:** `Feature` (anything with `apply(heights) -> FeatureResult`), `HeightSource`, `HeightRule` (`FollowTerrain`, `FixedGrade`) and `EdgeDepthSource`.
- **Surface areas as the common currency.** Roads and features each return `SurfaceArea(name, surface, mask)`. The same areas drive the surface map, the berm gaps and the forest clearances.
- **Windows, not whole maps.** Expensive per-feature work runs on a `GridWindow` round the feature (`GridWindows.around(polyline, reach)`), not on the whole grid.
- **Typed errors.** Layout problems raise `LayoutFormatError(field_path, problem)`, a `ValueError`. Build checks raise `ValueError`. The CLI turns both into `error: …` and exit code 1.

## Main data flow

```
load_layout(path) ──────────────────────► QuarryLayout
                                             │
build(layout)                                │
  pit_height_field ─────────────────────► PitHeightField (outline, signed distance, terrace, hillside, noise)
  QuarryBuilder.terrain
    road_network ───────────────────────► RoadNetwork (roads, ramps, links)
    heights_with_roads ─────────────────► carved heights
    road_areas ─────────────────────────► road SurfaceAreas
    climb_lanes ────────────────────────► ClimbLaneGeometry[]
    feature_set(...).apply ─────────────► FeatureResult (final heights, feature areas)
  surface_map ──────────────────────────► SurfaceGrid
  ForestPathBuilder, ForestMask ────────► trail, viewpoints, fences, forest mask
  area anchor builders, StartSlopeCheck ► anchors
  BenchmarkRouteBuilder ────────────────► benchmark route
                                             │
                                             ▼
                                        QuarryBuild ──► to_json
```

## Layout reading

`LayoutReader` reads the top level and hands each section to its own reader in `services/layout/<name>_section.py`. Readers use `LayoutFields`, which tracks the field path and checks each value's type and range as it reads it:

```python
def read(self, fields: LayoutFields) -> Hillside:
    uphill_direction = fields.pair(LAYOUT_UPHILL_DIRECTION_KEY)
    ...
    return Hillside(fields.non_negative_number(LAYOUT_GRADE_KEY), uphill_direction)
```

Every section has a matching writer, so `save_layout(load_layout(path))` round-trips.

## Python version constraints

| Environment | Python | What runs there |
|---|---|---|
| Poetry | 3.14 | `cli/`, `services/`, tests |
| Unreal | 3.11 | `services/` (for engine-side tooling) |

All code therefore stays **3.11-compatible**: no `type X = …` statements and no PEP 695 generics. Use `TypeAlias` and `TypeVar`. ruff and mypy target 3.11 to enforce this.

## Extending quarrygen

### Adding a layout field or section

1. Add the field to the right dataclass in `services/layout/quarry_layout.py`. A new section is an optional field on `QuarryLayout`, `None` when missing.
2. Add its key as a `LAYOUT_*_KEY` constant in `constants.py`, and any generic limit beside it.
3. Read and check it in the section's reader, and write it in the section's writer, in `services/layout/<name>_section.py`. A new section gets a new module and is wired into `LayoutReader` and `LayoutWriter`.
4. Use it in the stage that needs it.
5. Document it in the README's layout file section and on [Layout Parameters](Layout-Parameters).
6. If old files can no longer be read, raise `LAYOUT_FORMAT_VERSION`.
7. Add tests, in a separate session, as the [Development](Development) rules require.

### Adding a feature

1. Write a class with `apply(heights) -> FeatureResult` in its own module under `services/features/`. Take its collaborators (terrain, windows, distances) through its constructor. Return its surface areas.
2. Wire it into `FeatureSetBuilder` at the right point in the feature order.
3. If riders must cross it, decide how the berms treat it (see how climb lanes cut the safety berm).
4. Add its surface areas to the surface map order, and to the forest clearances if trees must stay off it.

### Adding a build output

1. Add the field to `QuarryBuild` and fill it in `QuarryBuilder.build`.
2. Add its key as a `BUILD_*_KEY` constant, and write and read it in `BuildWriter` and `BuildReader`, as plain lists.
3. If an older reader would misread the file, raise `BUILD_FORMAT_VERSION`.
4. Document it on [Build File](Build-File).
