# Troubleshooting

quarrygen prints the errors it expects as `error: <message>` on stderr and exits with code 1. Find your message below. Typer's usage errors, such as a missing argument, show a usage box and exit with code 2. Anything else shows a Python traceback.

Layout errors start with the exact path of the field, for example `layout.features.lobe_hollow.water_radius`. List items are counted from 0: `layout.climbs.lanes[1]` is the second lane.

## Files

| Message | Cause | Fix |
|---|---|---|
| `[Errno 2] No such file or directory: 'quarry_layout.json'` | The layout file doesn't exist. | Check the path. Relative paths are resolved from your current directory; from a game repository use `poetry -P`. |
| `<path>: is not valid JSON: Expecting ',' delimiter: line L column C (char N)` | A JSON syntax error. | Strict JSON allows neither comments nor trailing commas. |
| A traceback ending in `FileNotFoundError` after a successful build | The output file's folder doesn't exist. | Create the folder first. |

## Format version

| Message | Fix |
|---|---|
| `layout.format_version: format version 2 is newer than this quarrygen supports (1); update quarrygen` | Update the quarrygen submodule. See [Game Integration](Game-Integration#updating-quarrygen). |
| `layout.format_version: must be at least 1, is 0` | Set `format_version` to `1`. |

## Field types and ranges

| Message pattern | Example | Meaning |
|---|---|---|
| `<field>: missing` | `layout.terrace.face_slope: missing` | A required field is absent. |
| `<field>: must be an object` / `a list` / `a string` / `a whole number` | `layout.roads.rim_road: must be an object` | Wrong JSON type. |
| `<field>: must be a number` | `layout.terrace.floor_height: must be a number` | Wrong type. `true` and `"2.0"` are not numbers. |
| `<field>: must be greater than 0, is X` | `layout.features.start_pad.radius: must be greater than 0, is 0.0` | The field must be positive. |
| `<field>: must be at least 0, is X` | `layout.forest.road_clearance: must be at least 0, is -1.0` | The field can't be negative. |
| `<field>: must be greater than A and less than B, is X` | `layout.roads.entrance_ramp.grade: must be greater than 0.0 and less than 1.0, is 1.2` | Out of range. |
| `<field>: must be between A and B, is X` | `layout.edge_noise.distance.seed: must be between 0 and 9223372036854775807, is -1` | Out of range. |
| `<field>: must be one of [...], is 'X'` | `layout.features.scree_collapse.face: must be one of ['upper', 'lower'], is 'top'` | Use one of the listed values. |
| `<field>: must not be empty` / `must be a non-empty string` | `layout.climbs.lanes[0].name: must not be empty` | Give it a name. |
| `<field>: must be a list of 2 numbers` | `layout.outline.points[4]: must be a list of 2 numbers` | Points are `[x, y]`. |
| `<field>: must hold 2 numbers, holds N` | `layout.terrace.bench_heights: must hold 2 numbers, holds 3` | Exactly two values: upper, then lower. |
| `<field>: values must be greater than 0, are [...]` | `layout.map.size: values must be greater than 0, are [500.0, 0.0]` | Every value must be positive. |
| `<field>: needs at least N points, has M` | `layout.forest.trail.points: needs at least 2 points, has 1` | Add points. |
| `<field>: needs at least 1 lane` / `1 face` / `1 heap` / `1 leg` | `layout.climbs.lanes: needs at least 1 lane` | The list can't be empty. Remove the whole section instead if it's optional. |
| `<field>: names must be unique, are [...]` | `layout.forest.viewpoints: names must be unique, are ['west', 'west']` | Rename one. |

## Outline

| Message | Fix |
|---|---|
| `layout.outline.points: needs at least 3 points, has 2` | An outline needs at least three points. |
| `layout.outline.points[i]: [x, y] is outside the map (0..W, 0..D)` | Move the point inside `map.size`, or make the map bigger. |
| `layout.outline.points[i]: repeats the next point` | Remove the duplicate. The last point also counts as next to the first. |

A self-intersecting outline isn't reported, but gives a broken pit. Check the shape with `quarrygen outline` and by eye.

## Terrace and hillside

| Message | Fix |
|---|---|
| `layout.terrace.face_slope: must be at most 5.7, is X` | Faces steeper than about 80° aren't supported. |
| `layout.terrace.face_rounding: must be less than half the narrowest face width (W m), is X` | Lower `face_rounding`, lower `face_slope`, or raise the lower bench height (a taller face is wider). |
| `layout.terrace.shelf_width.max: must be at least min (A), is B` | Swap or fix the values. |
| `layout.terrace.shelf_width.min: must be at least twice the face rounding (A), is B` | Widen the shelf or lower `face_rounding`. |
| `layout.hillside.uphill_direction: must not be zero` | Give a direction, such as `[0, 1]` for north. |

## Roads

| Message | Fix |
|---|---|
| `entrance_ramp: needs L m of wall, the outline gives A m` (or `floor_ramp`) | The ramp can't get down its face within half the outline. Lower the bench, raise the ramp's `grade`, or move `start_angle_degrees`. See [Layout Recipes](Layout-Recipes#move-a-ramp). |
| `layout.roads: missing` | `features`, `forest`, `anchors` and `build` need roads. |

## Features

| Message | Fix |
|---|---|
| `layout.features.safety_berm.width: gives a steepest slope of S, more than max_slope M` | The berm is too steep to ride: π × height / width > `max_slope`. Widen it, lower it, or raise `max_slope`. |
| `layout.features.lobe_hollow.water_radius: must be less than radius (R), is W` | The water must fit inside the bowl. |
| `layout.features.outer_berm.curve_length: must be at most width (W), is C` | The curve must fit inside the band. |
| `layout.features: missing` | `build` needs every section. |

## Surfaces

| Message | Fix |
|---|---|
| `layout.surfaces.names: has no surface 'X', which area 'Y' uses` | Add `X` to `surfaces.names`, or fix the spelling where area `Y` names it. Names are case-sensitive. |
| `layout.surfaces.zones.face: must be one of [...], is 'X'` | A zone's surface must be in `surfaces.names`. |
| `layout.surfaces.names: must hold at most 256, holds N` | The surface grid stores 8-bit indices. Merge some surfaces. |

## Anchors

| Message | Fix |
|---|---|
| `<name>: a slope of H m at grade G is too short for a crest radius …` | The arcs of a climb lane or rubble slope need more height than the face has. Use smaller radii. |
| `<lane>: the upper slope ends X m past the start of the lower one` | The foot arc on the shelf reaches the crest of the lower slope. Use smaller radii, move a `foot_offset`, or widen the shelf there with `extra_width`. |
| `<lane>: at grade G the crest doesn't reach the ground within 100.0 m of the outline …` | The hillside behind the rim rises as fast as the lane, or the lane starts too far out. Use a steeper `grade` or a smaller `foot_offset`. |
| `anchor <name>: ground slope S is steeper than start_max_slope M` | A climb lane start or a course's first point is on a slope. Move it, put a `start_pad` under it, change the lane's `run_in` or `foot_offset`, or raise `start_max_slope`. |
| `layout.anchors.pick_up.heap: names no spoil heap: 'X'` | Use the `name` of a heap in `features.spoil_heaps.heaps`. |
| `layout.anchors.pick_up.heap: spoil heap 'X' has no long_side` | Give that heap a `long_side`. |
| `layout.anchors.benchmark_route.legs[i]: names no path: 'X', known [...]` | Use one of the listed road names, or `trail`. |
| `viewpoint X: the trail passes through its rim point` | Change that viewpoint's `angle_degrees`, or move the trail points away from the rim. |
| `layout.anchors.benchmark_route.legs[i]: names no anchor: 'X'` | Use an anchor the build makes, for example `main_climb_start`. See [Anchors](Surfaces-Forest-and-Anchors#anchors). |

## Results look wrong

| Symptom | Likely cause |
|---|---|
| The pit has odd pockets, ridges or islands | The outline crosses itself. Check the point order. |
| The terrain in the engine is mirrored or upside down | Row 0 of the grids is the south edge. Flip the rows, and check the axis mapping. See [Build File](Build-File#coordinates-and-headings). |
| Anchors face the wrong way in the engine | Yaw is counter-clockwise from east. Unreal's yaw is clockwise. |
| Trees grow on a road or a berm | The forest mask wasn't used, or `road_clearance` is 0. |
| No trees anywhere | The rim road's `offset` leaves no room before the map edge, or the outer berm band covers the rest. |
| A build takes much longer than expected | The work grows with the map's area. A 1 km map takes about a minute. |
| Two builds differ | Different layouts or quarrygen versions. The same layout and version always give the same build. |
