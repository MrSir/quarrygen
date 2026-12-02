# quarrygen

![unit](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=unit&label=unit)
![integration](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=integration&label=integration)

Lays out an open-pit quarry map from one layout file. The pit's top rim is a closed centripetal Catmull-Rom spline, sampled into a polyline, and every point on the map can ask its signed distance to that outline (negative inside the pit), so later levels and features are offsets of one shape. A terrace profile turns that distance into the heights of a bare pit: ground, rim face, a level shelf, a lower face and a flat floor, set into a tilted hillside, with seeded edge noise. Haul roads and ramps are then laid out along the pit and carved into those heights. Pure Python with NumPy, no engine imports.

Agents: load the quarrygen skill in [`.claude/skills/quarrygen/SKILL.md`](.claude/skills/quarrygen/SKILL.md).

## Install
Python 3.14 and Poetry:

```
poetry install
```

## Commands
```
poetry run quarrygen outline <layout.json> [--spacing <metres>]
```

- `outline` prints the map size, the outline's control point and segment counts, its length and area, its bounding box and its margins to each map edge. `--spacing` is the polyline sample spacing, 1 m by default.

Errors print `error: <message>` and exit with 1: a missing file, invalid JSON, a missing or invalid field, or a layout file with a newer format version. Typer's own usage errors (a missing or unknown option) exit with 2.

## Layout file
```
{
  "format_version": 1,
  "map": { "size": [<width m>, <depth m>] },
  "outline": { "points": [[<x m>, <y m>], ...] },
  "terrace": {
    "floor_height": <m>,
    "bench_heights": [<upper bench m>, <lower bench m>],
    "face_slope": <rise over run, at most 2.0>,
    "face_rounding": <m>,
    "shelf_width": {
      "min": <m>, "max": <m>,
      "wide_spots": [{ "angle_degrees": <deg>, "spread_degrees": <deg> }, ...]
    }
  },
  "hillside": { "grade": <rise over run>, "uphill_direction": [<x>, <y>] },
  "edge_noise": {
    "distance": { "seed": <int>, "amplitude": <m>, "wavelength": <m> },
    "face": { "seed": <int>, "amplitude": <m>, "wavelength": <m> }
  },
  "roads": {
    "surfaces": { "road": "<surface name>", "ramp": "<surface name>" },
    "crossfall": <rise over run>,
    "shoulder": { "width": <m>, "slope": <rise over run> },
    "smoothing_length": <m>,
    "link_length": <m>,
    "rim_road": { "width": <m>, "offset": <m> },
    "entrance_road": { "width": <m>, "points": [[<x m>, <y m>], ...] },
    "shelf_loop": { "width": <m> },
    "entrance_ramp": {
      "width": <m>, "grade": <rise over run>, "start_angle_degrees": <deg>,
      "direction": "clockwise" | "counterclockwise", "face_offset": <m>
    },
    "floor_ramp": { ...same fields as entrance_ramp }
  }
}
```

Coordinates are metres, origin at the map's south-west corner, x east, y north. The outline needs at least 3 points, each inside the map, with no point repeating the next one. The spline passes through every point and closes back to the first.

`terrace`, `hillside`, `edge_noise` and `roads` are optional; heights need `terrace`, roads need `terrace` and `roads`.

- `terrace`: the floor is level at `floor_height`; the shelf is level one lower bench above it; the rim is one upper bench above the shelf. Each face starts `face_rounding` metres inside the outline, falls at `face_slope`, and has its top and toe rounded over `face_rounding` metres either side. The rounding must be less than half the narrowest face width, and `shelf_width.min` at least twice the rounding.
- `shelf_width`: the shelf is `min` wide and widens towards `max` at each wide spot, a bump centred on `angle_degrees` (counter-clockwise from east, round the outline's centroid) with a spread of `spread_degrees`.
- `hillside`: the ground and the rim rise at `grade` towards `uphill_direction`, from zero at the outline's lowest point, so the upper face grows taller uphill. The shelf and the floor stay level. Missing means flat.
- `edge_noise`: seeded 2D value noise. `distance` is added to the signed distance, so every edge wanders; `face` is added to the heights on the faces only, fading to zero at their tops and toes. Missing means no noise.
- `roads`: five roads are laid out from the bare pit and carved into its heights. Each road is level side to side apart from a crown that falls at `crossfall` from its centreline to each edge. Beyond each edge a shoulder blends back to the terrain over `shoulder.width` and is never steeper than `shoulder.slope` or the terrain beside it: the linear blend takes up a step at the edge of at most 5 % of the shoulder width, and a cut or fill batter at `shoulder.slope` takes up the rest, so a road on a face sits in a cut on one side and on a fill on the other. `surfaces.road` names the surface of every road and link, `surfaces.ramp` that of the two ramps.
  - `rim_road`: a closed road `offset` metres outside the outline, following the ground smoothed over `smoothing_length`.
  - `entrance_road`: from the first point (normally on the map edge) through the others to the nearest point of the rim road's centreline, following the ground smoothed.
  - `shelf_loop`: a closed, level road along the middle of the level shelf.
  - `entrance_ramp`: down the upper face from the rim to the shelf; `floor_ramp`: down the lower face from the shelf to the floor. A ramp starts at the outline point nearest `start_angle_degrees` (round the outline's centroid, counter-clockwise from east) and runs along the wall in `direction`, falling at `grade` from the face's top height to its toe height. Its centreline follows the line where the bare face is as high as the ramp, moved `face_offset` metres outwards (positive: into the wall, so the ramp sits in a cut; negative: out over the drop, so it sits on a fill).
  - Links: a level-ish road of the ramp's width and `link_length` long joins each ramp's top to the road above it (the rim road, or the shelf loop for the floor ramp) and the entrance ramp's foot to the shelf loop.

## Layout
```
src/quarrygen/
  cli/app.py          Typer CLI: outline
  constants.py        shared generic constants
  units.py            unit conversions
  services/<name>/    pure-Python core: geometry, layout, outline, profile, roads
```

Python API:

- `quarrygen.services.layout.layout_file`: `load_layout(path) -> QuarryLayout`, `save_layout(layout, path)`, `LayoutReader`, `LayoutWriter`; invalid files raise `LayoutFormatError`.
- `quarrygen.services.outline.outline_sampler`: `sample_outline(points, spacing=1.0)` returns the closed polyline as an `(n + 1, 2)` array whose last vertex repeats the first.
- `quarrygen.services.outline.signed_distance`: `signed_distance(points, polyline)` for any `(..., 2)` array of points, such as a whole map grid; `SignedDistanceField` keeps one polyline for many calls.
- `quarrygen.services.profile.pit_height_field`: `heights(layout, spacing=1.0)` returns the bare-pit heights at the map's vertices as a `(rows, columns)` array, row 0 at y = 0; `pit_height_field(layout)` returns the `PitHeightField` for any `(..., 2)` array of points.
- `quarrygen.services.roads.road_network`: `road_network(layout)` returns the `RoadNetwork` (rim road, entrance road, shelf loop and the two ramps with their links, each a `Road` with a centreline, width, surface and height rule, plus the junctions between them); `heights_with_roads(layout, spacing=1.0)` returns the bare-pit heights with every road carved in; `road_areas(network, shape)` returns each road's footprint on the vertex grid as a `SurfaceArea` (name, surface, mask), roads first and ramps last. `RoadCarver.carve(heights, road, protected)` carves one road and leaves the cells in `protected` (earlier roads' footprints) outside its own footprint untouched.
- `quarrygen.services.profile.terrace_profile`: `terrace_height(distance, shelf_widths, (upper_bench, lower_bench), face_slope, face_rounding)` maps signed distance to height above the floor; `TerraceProfile` also gives the face weight used by the face noise.

The Poetry environment is Python 3.14. The code stays Python 3.11 compatible because it may also run in Unreal's bundled Python.

## Checks
```
poetry run ruff check
poetry run ruff format --check
poetry run mypy
```

## Tests
```
poetry run pytest tests
```

`tests/unit/quarrygen/` and `tests/integration/quarrygen/` mirror `src/quarrygen/`. Fixture layouts live in `tests/fixtures/`. On Windows, add `--basetemp <private folder>` if pytest cannot use its default temp folder.
