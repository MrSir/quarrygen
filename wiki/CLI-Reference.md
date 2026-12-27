# CLI Reference

quarrygen has four commands:

```
quarrygen outline <layout.json> [--spacing <metres>]
quarrygen build <layout.json> <build.json>
quarrygen walls <layout.json> <relief maps folder> <output folder>
quarrygen relief <mesh.json> <relief map.json> [--spacing <metres>]
```

Run them through Poetry: `poetry run quarrygen …` from the quarrygen folder, or `poetry -P <quarrygen folder> run quarrygen …` from anywhere else. `quarrygen --help` and `quarrygen <command> --help` print the usage.

## Exit codes

| Code | When |
|---|---|
| 0 | Success. |
| 1 | An expected error, printed as `error: <message>` on stderr: a missing or unreadable file, invalid JSON, a missing or invalid layout field, a layout with a newer format version, or a build check that failed. See [Troubleshooting](Troubleshooting). |
| 2 | A usage error from Typer, such as a missing argument or an unknown option. Typer prints a usage box. |

Anything else, such as a crash or an output folder that doesn't exist, shows a Python traceback.

## `outline`

Prints the size, length and area of a layout's outline, and its margins to each map edge.

```bash
poetry run quarrygen outline quarry_layout.json
```

```
map 500.0 x 500.0 m
outline 16 control points, 640 polyline segments
length 628.1 m, area 31397 m2
bounding box 200.0 x 200.0 m, from (150.0, 150.0) to (350.0, 350.0)
edge margins west 150.0, east 150.0, south 150.0, north 150.0 m
```

| Argument or option | Default | Meaning |
|---|---|---|
| `layout` | required | The layout JSON file. Only `format_version`, `map` and `outline` are used, but the whole file is read and checked. |
| `--spacing` | `1.0` | The distance between polyline samples along the outline, in metres. At least `0.01`. Smaller values give a slightly more exact length and area. |

| Output line | Meaning |
|---|---|
| `map` | `map.size`, width (x) by depth (y). |
| `outline` | The number of control points in `outline.points`, and the number of segments in the sampled closed polyline. |
| `length`, `area` | The rim outline's length and enclosed area, measured on the sampled polyline. |
| `bounding box` | The polyline's size and its south-west and north-east corners. The spline passes through every control point and can bulge a little past them. |
| `edge margins` | The distance from the bounding box to each map edge. Everything outside the pit (rim road, forest, trail, outer berm) has to fit in these margins. |

Use it after every outline change.

## `build`

Runs the whole layout and writes the [Build File](Build-File).

```bash
poetry run quarrygen build quarry_layout.json quarry_build.json
```

```
wrote quarry_build.json
```

| Argument | Meaning |
|---|---|
| `layout` | The layout JSON file. It needs every section. See [Layout File](Layout-File#sections). |
| `output` | The build JSON file to write. An existing file is overwritten. Its folder must already exist. |

- The build runs at 1 m vertex spacing. To build at another spacing, call `build(layout, spacing)` from Python. See [Python API](Python-API).
- The output file is written only after the whole build has succeeded, so a failed build leaves an earlier file untouched.
- The same layout always gives the same file. Two builds of one layout are byte-identical.
- Time: about 15 seconds for a 500 m map, about a minute for a 1 km map. The work grows with the number of vertices, so doubling the map side takes about four times as long.

Before it writes anything, `build` also checks that every climb lane start and every course's first point stand on ground no steeper than `anchors.start_max_slope`:

```
error: anchor main_climb_start: ground slope <slope> is steeper than start_max_slope 0.05
```

## `walls`

Builds the wall sections listed in the layout's `walls` section and writes one JSON file per section, named after it, with 4 LODs and a collision mesh.

| Argument | Meaning |
|---|---|
| `layout` | The layout JSON file. It needs a `walls` section. |
| `relief_maps` | The folder holding the relief maps that scanned sections name. |
| `output` | The folder to write to. It is created if it doesn't exist. |

## `relief`

Projects a cliff mesh flat into a relief map, which scanned wall sections take their shape from.

| Argument or option | Default | Meaning |
|---|---|---|
| `mesh` | required | A JSON file with `vertices` in metres and `triangles`. |
| `output` | required | The relief map JSON file to write. |
| `--spacing` | see `--help` | The relief map's cell size in metres. |

## Paths

Relative paths are resolved against your current directory. Use `poetry -P` from a game repository so that this is the game repository's folder, not quarrygen's. See [Game Integration](Game-Integration#running-from-the-game-repository).
