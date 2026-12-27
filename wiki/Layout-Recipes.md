# Layout Recipes

Common changes to a layout file, and what to check after each. Field details are on [Layout Parameters](Layout-Parameters).

A good working loop:

1. Change one thing.
2. Run `quarrygen outline` if you touched the outline.
3. Run `quarrygen build`.
4. Look at the result in your game or viewer. Then change the next thing.

## Start a new quarry

Copy `tests/fixtures/terraced_circle_build_layout.json` into your game repository and change it step by step:

1. Set `map.size` to your map's size.
2. Replace `outline.points` with your rim, running round the pit in order. Run `quarrygen outline` and check the edge margins: the rim road (`roads.rim_road.offset` plus half its width), its shoulder, the forest and `features.outer_berm.width` all have to fit between the rim and the map edge.
3. Set the `terrace` heights and widths.
4. Place the ramps, then the features, then the climb lanes, then the anchors, building after each.

The fixture's positions (heaps, pad, lobe, courses, trail points, benchmark `to` points) are absolute map coordinates. Move every one of them when your pit is somewhere else.

## Reshape the pit

- **Add a bay or a lobe to the rim:** add outline points. The spline passes through every point, so three or four points close together make a tight bend. Keep consecutive points apart and don't let the curve cross itself.
- **Make the pit deeper:** raise `terrace.bench_heights`. Both faces get longer at the same `face_slope`, so the pit floor gets smaller. Check that the ramps still fit (see below).
- **Make the walls gentler or steeper:** change `terrace.face_slope`, at most `5.7`. For steep walls also lower `terrace.face_rounding`, set `roads.shoulder.cut_slope` to the same slope, and move the lanes' `foot_offset`s, because the toe moves back. If you lower it a lot, the faces get wider and the floor smaller.
- **Widen the shelf in one place:** add an entry to `terrace.shelf_width.wide_spots` with the direction and spread, and raise `shelf_width.max` or give the spot an `extra_width` if needed.
- **Make the edges less regular:** raise `edge_noise.distance.amplitude` (the edges wander further) or lower its `wavelength` (they wander more often). Set the amplitude to `0` to turn the noise off without removing the section.
- **Try another look with the same shape:** change `edge_noise.distance.seed` and `edge_noise.face.seed`.

## Move a ramp

Change `start_angle_degrees` to move where the ramp leaves the top of its face, and `direction` to make it run the other way round the wall.

The ramp needs `bench height / grade` metres of wall to get down its face. If the outline is too short in that direction, the build stops:

```
error: entrance_ramp: needs <length> m of wall, the outline gives <available> m
```

Lower the bench height, raise the ramp's `grade` (keep it rideable), or start the ramp somewhere with more wall ahead of it.

Use `face_offset` to decide whether the ramp is cut into the wall (positive) or built out over the drop on a fill (negative).

## Add or move a climb lane

Add an entry to `climbs.lanes`:

```json
{
  "name": "east_climb",
  "angle_degrees": 10.0,
  "faces": [{ "face": "lower", "foot_offset": 6.0 }],
  "grade": 0.65,
  "width": 8.0,
  "blend": 3.0,
  "run_out": 6.0,
  "run_in": 12.0,
  "surface": "Gravel"
}
```

Then check:

- **The start is flat enough.** The build places `east_climb_start` on the ground `run_in` metres past the lane's foot and fails if the ground there is steeper than `anchors.start_max_slope`. Move the lane, change `foot_offset`, or change `run_in`.
- **The lane misses the roads.** Lanes never change road footprints. Where a road crosses a lane, the road wins and the lane blends back to it. A road close to the top of a lane shortens the lane's run-out blend, but the slope keeps its grade.
- **The surface is listed** in `surfaces.names`.

To climb both faces in one line, list both faces. The lane leaves the shelf between them as it is. Give each face its own `foot_offset`, so that each foot clears the road below it (for example the shelf loop).

## Add a spoil heap

Add an entry to `features.spoil_heaps.heaps` with a unique `name`, a `centre`, `height`, `top_radius` and `slope`. Put it on fairly flat ground away from roads: the heap is added on top of whatever is there.

For the pick-up exercise, give the heap a `long_side` and point `anchors.pick_up.heap` at it.

## Add a practice course

Add an entry to `anchors.courses` with at least two named points. The build makes one anchor per point, named `<course>_<point>`, each facing the next. The first point is a start, so it must stand on ground no steeper than `anchors.start_max_slope`. A level `features.start_pad` under it is the easy way to get that.

## Add a surface

1. Add the name to `surfaces.names`. The order matters to the game: the build file stores an index into this list for every vertex. Add new names at the end, so existing indices don't change.
2. Use it in a section's `surface` field or in `surfaces.zones`.

A surface that isn't listed stops the build with `error: layout.surfaces.names: has no surface 'Mud', which area 'lobe_hollow_mud' uses`.

## Add a viewpoint

Add an entry to `forest.viewpoints` with a unique name and an `angle_degrees` along the rim. quarrygen places it on the rim edge, draws a fence line along the rim, clears trees round it, and runs a tree-free spur from it to the nearest point of the trail. Check that the trail passes near enough for the spur to be short.

## Change the benchmark route

Edit `anchors.benchmark_route.legs`. A route usually starts on the entrance road, follows the rim road part way round, and visits the practice areas:

```json
"legs": [
  { "path": "entrance_road" },
  { "path": "rim_road", "to": [130.0, 200.0], "direction": "clockwise" },
  { "path": "trail" },
  { "anchors": ["main_climb_start", "balance_start"] }
]
```

Each path leg starts where the route has got to, so legs chain together. `to` only needs to be near the path: the leg ends at the path point nearest it. Lower `spacing` for more waypoints.

## Remove noise and tilt for a test map

Delete the `edge_noise` and `hillside` sections. The pit becomes perfectly regular and the ground flat, which makes heights easy to check by hand.
