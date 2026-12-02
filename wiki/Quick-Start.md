# Quick Start

This page builds the test fixture quarry, looks inside the build file, and then makes one change and rebuilds. It assumes you have done the [Installation](Installation).

## 1. Copy a starting layout

quarrygen ships with small fixture layouts in `tests/fixtures/`. `terraced_circle_build_layout.json` has every section, so it builds a complete quarry: a round pit 200 m across on a 500 m map, with both ramps, two climb lanes, two spoil heaps, a forest trail with two viewpoints and a benchmark route.

Copy it somewhere outside the repository, so you can edit it freely:

```bash
mkdir -p ~/quarry
cp tests/fixtures/terraced_circle_build_layout.json ~/quarry/quarry_layout.json
```

## 2. Check the outline

```bash
poetry run quarrygen outline ~/quarry/quarry_layout.json
```

```
map 500.0 x 500.0 m
outline 16 control points, 640 polyline segments
length 628.1 m, area 31397 m2
bounding box 200.0 x 200.0 m, from (150.0, 150.0) to (350.0, 350.0)
edge margins west 150.0, east 150.0, south 150.0, north 150.0 m
```

Run `outline` after every change to the outline points. The edge margins tell you how much room is left for the rim road, the forest and the outer berm.

## 3. Build

```bash
poetry run quarrygen build ~/quarry/quarry_layout.json ~/quarry/quarry_build.json
```

```
wrote /home/you/quarry/quarry_build.json
```

This takes about 15 seconds on the 500 m fixture, and about a minute on a 1 km map. The same layout always gives the same build, byte for byte.

## 4. Look inside the build file

The build file is plain JSON. Read it with any Python, no NumPy needed:

```python
import json

with open("quarry_build.json") as file:
    build = json.load(file)

print(build["spacing"], len(build["heights"]), len(build["heights"][0]))
print(build["surfaces"]["names"])
print([anchor["name"] for anchor in build["anchors"]])
print(len(build["benchmark_route"]), "route waypoints")
```

```
1.0 501 501
['Dirt', 'Stones', 'LooseDirt', 'Gravel', 'MudShallow', 'MudDeep', 'HardDirt', 'Rock', 'Grass']
['main_climb_start', 'main_climb_start_gate', 'main_climb_top_gate', 'short_climb_start', 'short_climb_start_gate', 'short_climb_top_gate', 'balance_start', 'balance_lane_start', 'balance_lane_end', 'pick_up_start', 'pick_up_exit_gate', 'boom_gate', 'free_roam_start', 'west_viewpoint', 'north_west_viewpoint']
33 route waypoints
```

A 500 m map at 1 m spacing has 501 × 501 vertices. Row 0 is at y = 0 (the south edge) and column 0 at x = 0 (the west edge). Every field is described in [Build File](Build-File).

## 5. Make a change and rebuild

Turn the short climb lane to the north-east. In `quarry_layout.json`, find the lane named `short_climb` under `climbs.lanes` and change its angle:

```json
{
  "name": "short_climb",
  "angle_degrees": 45.0,
  ...
}
```

Angles are measured counter-clockwise from east, round the outline's centroid: 0° is east, 90° is north. The lane now climbs the lower face at the outline point nearest 45°.

Rebuild:

```bash
poetry run quarrygen build ~/quarry/quarry_layout.json ~/quarry/quarry_build.json
```

At 45° the build succeeds. Had the lane's new start landed on ground steeper than `anchors.start_max_slope`, the build would stop with an error that names the anchor:

```
error: anchor short_climb_start: ground slope <slope> is steeper than start_max_slope 0.05
```

In that case move the lane, or change its `run_in`, until the start is on flat ground. See [Layout Recipes](Layout-Recipes#add-or-move-a-climb-lane).

## Where next

- Every field of the layout file: [Layout Parameters](Layout-Parameters).
- What each stage of the build does: [How It Works](How-It-Works).
- Using the build file in a game: [Build File](Build-File) and [Game Integration](Game-Integration).
