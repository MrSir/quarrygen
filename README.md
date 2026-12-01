# quarrygen

![unit](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=unit&label=unit)
![integration](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=integration&label=integration)

Lays out an open-pit quarry map from one layout file. The pit's top rim is a closed centripetal Catmull-Rom spline, sampled into a polyline, and every point on the map can ask its signed distance to that outline (negative inside the pit), so later levels and features are offsets of one shape. Pure Python with NumPy, no engine imports.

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
  "outline": { "points": [[<x m>, <y m>], ...] }
}
```

Coordinates are metres, origin at the map's south-west corner, x east, y north. The outline needs at least 3 points, each inside the map, with no point repeating the next one. The spline passes through every point and closes back to the first.

## Layout
```
src/quarrygen/
  cli/app.py          Typer CLI: outline
  constants.py        shared generic constants
  units.py            unit conversions
  services/<name>/    pure-Python core: geometry, layout, outline
```

Python API:

- `quarrygen.services.layout.layout_file`: `load_layout(path) -> QuarryLayout`, `save_layout(layout, path)`, `LayoutReader`, `LayoutWriter`; invalid files raise `LayoutFormatError`.
- `quarrygen.services.outline.outline_sampler`: `sample_outline(points, spacing=1.0)` returns the closed polyline as an `(n + 1, 2)` array whose last vertex repeats the first.
- `quarrygen.services.outline.signed_distance`: `signed_distance(points, polyline)` for any `(..., 2)` array of points, such as a whole map grid; `SignedDistanceField` keeps one polyline for many calls.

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
