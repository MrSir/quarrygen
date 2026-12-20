# Build File

`quarrygen build` writes everything an engine needs into one JSON file. It is plain JSON (nested lists and objects), so any Python, including an engine's bundled Python, reads it with the standard `json` module. No NumPy needed.

## Format

```
{
  "format_version": 1,
  "spacing": <m between vertices>,
  "heights": [[<m>, ...], ...],
  "surfaces": {
    "names": ["<surface name>", ...],
    "indices": [[<index into names>, ...], ...]
  },
  "forest_mask": [[0 | 1, ...], ...],
  "anchors": [{ "name": "<name>", "position": [<x m>, <y m>, <z m>], "yaw_degrees": <deg> }, ...],
  "benchmark_route": [<anchor>, ...],
  "trail": [[<x m>, <y m>, <z m>], ...],
  "fences": [{ "name": "<viewpoint name>", "points": [[<x m>, <y m>, <z m>], ...] }, ...],
  "cut_faces": [{ "piece": "<mesh name>", "position": [<x m>, <y m>, <z m>], "yaw_degrees": <deg>, "pitch_degrees": <deg>, "scale": [<x>, <y>, <z>] }, ...],
  "toe_walls": [{ "position": [<x m>, <y m>, <z m>], "yaw_degrees": <deg>, "size": [<thickness m>, <width m>, <height m>] }, ...]
}
```

| Key | Type | Meaning |
|---|---|---|
| `format_version` | whole number | The build file format version, currently 4. |
| `spacing` | number | Metres between vertices. `1.0` from the CLI. |
| `heights` | rows × columns numbers | The final terrain height at every vertex, in metres. |
| `surfaces.names` | list of strings | The layout's `surfaces.names`, in the same order. |
| `surfaces.indices` | rows × columns whole numbers | An index into `names` for every vertex, 0 to 255. |
| `forest_mask` | rows × columns of 0 or 1 | 1 where trees may grow. See [Forest mask](Surfaces-Forest-and-Anchors#forest-mask). |
| `anchors` | list of anchors | Every named anchor: climbs, courses, pick-up, entrance, viewpoints, in that order. See [Anchors](Surfaces-Forest-and-Anchors#anchors). |
| `benchmark_route` | list of anchors | The route's waypoints in order, named `benchmark_route_000` onwards. |
| `trail` | list of `[x, y, z]` | The forest trail, from the rim road and back to it, on the terrain. |
| `fences` | list of named polylines | One fence line per viewpoint, on the terrain, named after the viewpoint. |
| `cut_faces` | list of placements | Rock-face pieces: mesh name, bottom centre of the back plane, the way it faces, tilt back from vertical and scale. Empty without a `cut_faces` section. |
| `toe_walls` | list of boxes | Upright collision walls at the foot of the cut faces: box centre, the way it faces, and thickness, width and height in metres. Empty without `toe_wall_height`. |
| `rocks` | list of placements | Boulders: mesh name, the point under its base centre, yaw, pitch and roll in degrees, and one uniform scale. Empty without a `rocks` section. |

## Grids

`heights`, `surfaces.indices` and `forest_mask` are grids of the same shape, row-major:

- `grid[row][column]` is the vertex at `x = column × spacing`, `y = row × spacing`;
- row 0 is the south edge (y = 0), the last row the north edge;
- column 0 is the west edge (x = 0), the last column the east edge.

A map of `width × depth` metres at 1 m spacing has `depth + 1` rows of `width + 1` values.

Many engines and image formats put row 0 at the top (north). Flip the rows when you turn a grid into a heightmap or a texture.

## Coordinates and headings

Positions are metres in map space: origin at the south-west corner, x east, y north, z up. `yaw_degrees` is counter-clockwise from +x, seen from above.

Converting to an engine is the game's job. For Unreal Engine (centimetres, left-handed, Z up, yaw clockwise from +X seen from above):

| Map | Unreal, with north mapped to −Y | Unreal, with north mapped to +Y |
|---|---|---|
| `x` | `X = 100 × x` | `X = 100 × x` |
| `y` | `Y = −100 × y` | `Y = 100 × y` |
| `z` | `Z = 100 × z` | `Z = 100 × z` |
| `yaw_degrees` | `Yaw = −yaw_degrees` | `Yaw = yaw_degrees`, but the map appears mirrored |

Mapping north to −Y keeps the map's handedness, so it looks the same from above as in quarrygen. Add your landscape's world offset after scaling.

## Reading it

From any Python:

```python
import json

with open("quarry_build.json", encoding="utf-8") as file:
    build = json.load(file)

spacing = build["spacing"]
heights = build["heights"]
names = build["surfaces"]["names"]
surface_at = lambda row, column: names[build["surfaces"]["indices"][row][column]]
anchors = {anchor["name"]: anchor for anchor in build["anchors"]}
x, y, z = anchors["boom_gate"]["position"]
```

From the Poetry environment, `load_build` gives NumPy arrays and dataclasses back:

```python
from quarrygen.services.build.build_file import load_build

build = load_build("quarry_build.json")
build.heights.shape          # (rows, columns)
build.surfaces.name_grid()   # a grid of surface names
build.forest_mask.sum()      # vertices where trees may grow
```

## Size

The file holds three full-map grids written as JSON text. At 1 m spacing a 500 m map gives a file of about 4 MB; a 1 km map about four times that. It compresses well if you need to store it.

## Version

The format version is raised only when the format changes incompatibly. `load_build` rejects a file with a newer version than the installed quarrygen supports, with a `ValueError`:

```
format_version: 2 is newer than this quarrygen supports (1)
```

An engine-side reader that doesn't use quarrygen should check `format_version` itself.

## Keep it a build product

The build file is generated from the layout file and is fully reproducible. Treat it like any other build output: rebuild it when the layout or quarrygen changes, rather than editing it by hand. Whether a game commits it, or rebuilds it on every machine, is the game's choice.
