---
name: quarrygen
description: quarrygen quarry layout generator. Use when changing or inspecting a quarry layout file, or when changing or testing quarrygen itself.
---

# quarrygen

quarrygen turns one quarry layout JSON file into the geometry of an open-pit quarry map. Today it reads and writes the layout, samples the rim outline into a closed polyline, computes the signed distance to it over any grid of points, turns that distance into the bare pit's heights (terrace profile, hillside tilt, edge noise), lays out the haul roads and ramps and carves them into those heights, and adds the features on top (safety berms with gaps at the ramps, a lobe hollow, a scree collapse, spoil heaps, a start pad, an outer berm), each with its surface area. Paths to a game's layout file always arrive as arguments: read the calling project's own skill or docs for them.

## Layout file

The JSON is the source of truth for one quarry. Every number that describes that quarry (outline points, and later bench heights, widths, grades, surface names) goes in the file; generic values (sample spacing, tolerances, the format version) are in `src/quarrygen/constants.py`. Format and coordinates: [README](../../../README.md#layout-file).

- Metres, origin at the map's south-west corner, x east, y north.
- The outline is a closed centripetal Catmull-Rom spline through the points, in order. It passes through each point; keep consecutive points distinct and the curve free of self-intersections.
- Signed distance is negative inside the pit and positive outside; heights and features are functions of it.
- A file whose `format_version` is newer than the installed quarrygen is rejected.

## Commands

From the quarrygen folder run `poetry run quarrygen <command>`. From another folder (a game repo holding quarrygen as a submodule) use `poetry -P <quarrygen folder> run quarrygen <command>`, which keeps relative paths working.

- `outline <layout.json> [--spacing <metres>]`: the outline's control point count, segment count, length, area, bounding box and margins to the map edges. Use it after every outline change.

## Changing quarrygen itself

Follow [`CLAUDE.md`](../../../CLAUDE.md) in this repo: code and test rules, constants defined once, generic values only, no game data and no game paths. Never change git state; the developer commits here, then updates the submodule pointer in the game repo.

## Tests

- `poetry run pytest tests` runs the unit and integration tests. On Windows add `--basetemp <private folder>` if pytest cannot use its default temp folder.
- `poetry run ruff check`, `poetry run ruff format --check` and `poetry run mypy` must pass.
- Tests use the small fixture layouts in `tests/fixtures/`, never a game's layout.
