# Surfaces, Forest and Anchors

After the final heights are made, the build adds what a game needs on top of the terrain: a surface for every vertex, where trees may grow, the forest trail and viewpoint fences, and named anchors. None of these change the heights. The fields are listed under [`surfaces`](Layout-Parameters#surfaces), [`forest`](Layout-Parameters#forest) and [`anchors`](Layout-Parameters#anchors).

## Surface map

Every vertex gets one surface name, from `surfaces.names`. The map is painted in three passes, and later passes win:

1. **Zones.** Each vertex starts with its terrace zone's default from `surfaces.zones`: `outside`, `face`, `shelf` or `floor`. The zone comes from the [terrace coordinate](Terrace-Profile#terrace-coordinate), so it follows the noisy edges.
2. **Feature areas**, in feature order: lobe hollow (water, then mud), scree collapse, spoil heaps, start pad, rock garden, climb lanes, safety berm, outer berm.
3. **Road areas**: rim road, entrance road, shelf loop, the links, then the ramps.

So a road always wins over a feature, and a ramp wins over the road it joins.

The result is a `SurfaceGrid`: the tuple of `names`, and an 8-bit `indices` grid with one index into `names` per vertex. That is why `surfaces.names` may hold at most 256 names. Every surface used anywhere in the layout must be in the list, or the build stops:

```
error: layout.surfaces.names: has no surface 'Mud', which area 'lobe_hollow_mud' uses
```

quarrygen attaches no meaning to the names. The game decides what each one looks and rides like.

## Forest trail and viewpoints

### Trail

The trail is a curve (an open centripetal Catmull-Rom spline) through `forest.trail.points`, with one extra point at each end: the point of the rim road's centreline nearest the first and the last point. So the trail leaves the rim road, wanders through the forest, and comes back to it.

The route is resampled and smoothed like a road, then carved into the heights and painted with `trail.surface`. The paint covers the carve's flat, which is wider than `trail.width` when the grid is coarse, so that the trail shows from the saddle. The carved height follows the ground but never climbs more steeply than `trail.max_grade`, and meets any road it crosses at the road's height. Road footprints and both berms are not changed, and roads keep their own surface where the trail meets them.

In the build file the trail is a list of `[x, y, z]` points about a metre apart, with `z` read from the final heights.

### Viewpoints

Each viewpoint is a lookout on the rim:

- **Rim point.** The middle of a `fence_length` stretch of the noisy rim edge, centred on the outline point nearest `angle_degrees`.
- **Fence line.** A polyline `fence_length` long along the rim, `fence_offset` metres back from the edge, lifted onto the final heights. It is written to the build file under `fences`, named after the viewpoint. The game places a fence or railing along it.
- **Spur.** A straight line from the rim point to the nearest point of the trail, so the lookout can be reached. It is carved up to the first berm it reaches and painted up to the fence. Where it leaves the trail, it starts at the trail's height and does not reshape the trail's flat. The build stops if the trail passes through the rim point.
- **Sign anchor.** `<name>_sign`, `sign_distance` metres from the rim point towards the trail and `sign_offset` metres to the left of that line, facing the trail.
- **Anchor.** An anchor named after the viewpoint, at the rim point, facing the pit's centroid.

## Forest mask

The forest mask is a 0/1 grid, one value per vertex. 1 means trees may grow there. It is 1 only where all of these hold:

- the vertex is farther outside the outline than the rim road's `offset` (measured from the plain outline, without edge noise);
- it is more than `road_clearance` from every road footprint and from both berms;
- it is more than `trail.width / 2 + trail.clearance` from the trail and from every viewpoint's spur;
- it is more than the viewpoint's `radius` from every viewpoint's rim point.

The outer berm band along the map edges counts as a berm, so it is tree-free too.

The mask only says where trees may go. How dense the forest is, and which species grow where, is the game's scattering job.

## Anchors

An anchor is a named position on the final terrain with a heading:

```json
{ "name": "main_climb_start", "position": [276.469, 272.526, 2.0], "yaw_degrees": 39.693 }
```

(From the fixture build, with the numbers shortened. The file holds full-precision floats.)

`position` is `[x, y, z]` in metres, with `z` read from the final heights (bilinear between vertices). `yaw_degrees` is counter-clockwise from east (+x).

| Source | Anchors | Where | Facing |
|---|---|---|---|
| Each climb lane | `<lane>_start` | On the ground `run_in` metres past the lane's lowest foot | Up the lane |
| | `<lane>_start_gate` | At the lane's lowest foot | Up the lane |
| | `<lane>_top_gate` | Where the lane reaches the top of its highest face | Up the lane |
| Each course | `<course>_<point>` | At each point, in order | Towards the next point; the last faces the same way as the one before |
| `pick_up` | `<name>_start` | On the named heap's long side, `distance` metres from its centre along the long side's angle | Across the slope (the long side's angle plus 90°) |
| | `<name>_exit_gate` | At `exit_gate` | Away from the start |
| `entrance` | `boom_gate`, `free_roam_start` | That many metres along the entrance road from its first point | Along the road, inwards |
| Each viewpoint | `<viewpoint>` | At its rim point | Towards the pit's centroid |

In the build file the anchors are listed in that order: climbs, courses, pick-up, entrance, viewpoints.

### Start slope check

A rider spawned on a slope rolls away, so the build checks every climb lane start (`<lane>_start`) and every course's first point. The ground slope at each is measured over one vertex either side, and must be no steeper than `anchors.start_max_slope`:

```
error: anchor main_climb_start: ground slope <slope> is steeper than start_max_slope 0.05
```

The pick-up start is on the heap's slope on purpose and isn't checked.

## Benchmark route

The benchmark route is a chain of waypoints for a repeatable performance run through the whole map. It is built leg by leg from `anchors.benchmark_route.legs`:

- **Path leg.** Follows a road (by its name in the road network, see [Roads and Ramps](Roads-and-Ramps#the-roads)) or the forest `trail`. It starts at the path point nearest where the route has got to (the path's start, for the first leg) and ends at the path point nearest `to`. Without `to`, it goes to the far end of an open path, or once round a closed one. `direction` picks which way round a closed road; without it, the road's own order is used.
- **Anchors leg.** Goes straight through the named anchors, in order.

The points along each leg are spaced about `spacing` metres apart. Repeated points where legs meet are dropped. The waypoints are named `benchmark_route_000`, `benchmark_route_001` and so on, each placed on the final heights and facing the next.

A leg that names a path or an anchor that doesn't exist stops the build:

```
error: layout.anchors.benchmark_route.legs[1]: names no path: 'rim', known ['entrance_ramp', ...]
error: layout.anchors.benchmark_route.legs[3]: names no anchor: 'main_start'
```
