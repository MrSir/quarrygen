# quarrygen

![unit](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=unit&label=unit)
![integration](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=integration&label=integration)

Lays out an open-pit quarry map from one layout file. The pit's top rim is a closed centripetal Catmull-Rom spline, sampled into a polyline, and every point on the map can ask its signed distance to that outline (negative inside the pit), so later levels and features are offsets of one shape. A terrace profile turns that distance into the heights of a bare pit: ground, rim face, a level shelf, a lower face and a flat floor, set into a tilted hillside, with seeded edge noise. Pure Python with NumPy, no engine imports.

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
  }
}
```

Coordinates are metres, origin at the map's south-west corner, x east, y north. The outline needs at least 3 points, each inside the map, with no point repeating the next one. The spline passes through every point and closes back to the first.

`terrace`, `hillside` and `edge_noise` are optional; heights need `terrace`.

- `terrace`: the floor is level at `floor_height`; the shelf is level one lower bench above it; the rim is one upper bench above the shelf. Each face starts `face_rounding` metres inside the outline, falls at `face_slope`, and has its top and toe rounded over `face_rounding` metres either side. The rounding must be less than half the narrowest face width, and `shelf_width.min` at least twice the rounding.
- `shelf_width`: the shelf is `min` wide and widens towards `max` at each wide spot, a bump centred on `angle_degrees` (counter-clockwise from east, round the outline's centroid) with a spread of `spread_degrees`.
- `hillside`: the ground and the rim rise at `grade` towards `uphill_direction`, from zero at the outline's lowest point, so the upper face grows taller uphill. The shelf and the floor stay level. Missing means flat.
- `edge_noise`: seeded 2D value noise. `distance` is added to the signed distance, so every edge wanders; `face` is added to the heights on the faces only, fading to zero at their tops and toes. Missing means no noise.

## Layout
```
src/quarrygen/
  cli/app.py          Typer CLI: outline
  constants.py        shared generic constants
  units.py            unit conversions
  services/<name>/    pure-Python core: geometry, layout, outline, profile
```

Python API:

- `quarrygen.services.layout.layout_file`: `load_layout(path) -> QuarryLayout`, `save_layout(layout, path)`, `LayoutReader`, `LayoutWriter`; invalid files raise `LayoutFormatError`.
- `quarrygen.services.outline.outline_sampler`: `sample_outline(points, spacing=1.0)` returns the closed polyline as an `(n + 1, 2)` array whose last vertex repeats the first.
- `quarrygen.services.outline.signed_distance`: `signed_distance(points, polyline)` for any `(..., 2)` array of points, such as a whole map grid; `SignedDistanceField` keeps one polyline for many calls.
- `quarrygen.services.profile.pit_height_field`: `heights(layout, spacing=1.0)` returns the bare-pit heights at the map's vertices as a `(rows, columns)` array, row 0 at y = 0; `pit_height_field(layout)` returns the `PitHeightField` for any `(..., 2)` array of points.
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
