---
name: quarrygen
description: quarrygen quarry layout generator. Use when changing or inspecting a quarry layout file, building a quarry for an engine, or changing or testing quarrygen itself.
---

# quarrygen

quarrygen turns one quarry layout JSON file into an open-pit quarry map. In order: it samples the rim outline into a closed polyline and computes the signed distance to it; turns that distance into the bare pit's heights (terrace profile, hillside tilt, edge noise); lays out the haul roads and ramps and carves them in; adds the features (safety berms with gaps, a lobe hollow, a scree collapse, spoil heaps, a start pad, climb lanes, an outer berm), each with its surface area; and `build` returns everything an engine needs: final heights, a surface per vertex, a forest mask, a forest trail and viewpoint fences, and named anchors. The full manual is the [wiki](../../../wiki/Home.md); this skill is the working loop and the rules the wiki does not state. Paths to a game's layout file always arrive as arguments: read the calling project's own skill or docs for them.

Every field: [Layout Parameters](../../../wiki/Layout-Parameters.md). Common changes: [Layout Recipes](../../../wiki/Layout-Recipes.md). Error messages: [Troubleshooting](../../../wiki/Troubleshooting.md). Reading the output: [Build File](../../../wiki/Build-File.md).

## Layout file

The JSON is the source of truth for one quarry. Every number that describes that quarry (outline points, bench heights, widths, grades, positions, surface names) goes in the file; generic values (sample spacing, tolerances, the format version) are in `src/quarrygen/constants.py`. The format, every section's fields and what each does: [README](../../../README.md#layout-file).

Sections, each optional on its own, each building on the ones above it:

| Section | What it adds |
|---|---|
| `map`, `outline` | Map size; the rim outline, a closed centripetal Catmull-Rom spline through the points |
| `terrace`, `hillside`, `edge_noise` | The bare pit's heights from the signed distance |
| `roads` | Rim road, entrance road, shelf loop, two ramps and their links, carved in |
| `features` | Berms, lobe hollow, scree collapse, spoil heaps, start pad, rock garden (a ditch, optionally filled with boulders), rubble slopes, outer berm |
| `climbs` | Straight climb lanes up one or both faces at a set grade |
| `surfaces` | The engine's surface names and the default surface per terrace zone |
| `forest` | Forest mask clearances, the trail and the viewpoints |
| `anchors` | Area starts and gates, entrance, pick-up start, benchmark route |
| `rocks` | Boulder piles at face toes and spoil heaps and loose floor rocks, clear of roads, areas, the trail and each other |

- Metres, origin at the map's south-west corner, x east, y north. Angles and anchor yaws are degrees counter-clockwise from east.
- Keep consecutive outline points distinct and the curve free of self-intersections.
- Signed distance is negative inside the pit and positive outside; heights and features are functions of it.
- Surfaces are only names to quarrygen. Every surface the layout uses must be in `surfaces.names`; the game decides that list.
- A file whose `format_version` is newer than the installed quarrygen is rejected.

## Commands

From the quarrygen folder run `poetry run quarrygen <command>`. From another folder (a game repo holding quarrygen as a submodule) use `poetry -P <quarrygen folder> run quarrygen <command>`, which keeps relative paths working.

- `outline <layout.json> [--spacing <metres>]`: the outline's control point count, segment count, length, area, bounding box and margins to the map edges. Use it after every outline change.
- `build <layout.json> <build.json>`: runs the whole layout and writes the build file (README, Build file). Needs every section; about a minute for a 1 km map. A layout error, or an area start on ground steeper than `anchors.start_max_slope`, prints `error: ...` and exits with 1.
- `walls <layout.json> <output folder>`: builds the closed wall sections of both faces from the `walls` section, one JSON file each with 4 LODs (LOD0 also serves as the collision mesh), with gaps at ramps, climb lanes, rubble slopes and the scree collapse.

From Python, `quarrygen.services.build.quarry_build.build(layout)` returns the same `QuarryBuild`, and `quarrygen.services.build.build_file.to_json` / `load_build` write and read it.

## Changing quarrygen itself

Follow [`CLAUDE.md`](../../../CLAUDE.md) in this repo: code and test rules, constants defined once, generic values only, no game data and no game paths. Each new layout section gets a reader and writer in `services/layout/<name>_section.py` and a field on `QuarryLayout`, and its own entry in the README. Never change git state; the developer commits here, then updates the submodule pointer in the game repo.

## Tests

- `poetry run pytest tests` runs the unit and integration tests. On Windows add `--basetemp <private folder>` if pytest cannot use its default temp folder.
- `poetry run ruff check`, `poetry run ruff format --check` and `poetry run mypy` must pass.
- Tests use the small fixture layouts in `tests/fixtures/`, never a game's layout.
