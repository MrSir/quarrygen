# How It Works

A build turns one layout file into one build file, through a fixed chain of stages. Each stage reads the layout and the results of the stages before it. Nothing is random: the only noise is seeded from the layout, so the same layout always gives the same build.

```
layout.json
   │  load_layout                      check every field
   ▼
QuarryLayout
   │  sample_outline                   closed spline → polyline (1 m samples)
   │  SignedDistanceField              distance to the rim, negative inside
   │  PitHeightField                   terrace profile + hillside + edge noise
   ▼
bare pit heights
   │  road_network                     rim road, entrance road, shelf loop, ramps, links
   │  heights_with_roads               carve each road, then its shoulders
   ▼
carved heights + road areas
   │  climb_lanes                      survey each lane up its faces
   │  feature set                      lobe, scree, heaps, pad, lanes, safety berm, outer berm
   ▼
final heights + feature areas
   │  surface_map                      zones, then feature areas, then road areas
   │  forest paths + ForestMask        trail, viewpoints, fences; where trees may grow
   │  anchors + start slope check      climb, course, pick-up, entrance, viewpoint anchors
   │  BenchmarkRouteBuilder            waypoints along roads, the trail and anchors
   ▼
QuarryBuild ──► to_json ──► build.json
```

## 1. Outline and signed distance

The rim outline is a closed centripetal Catmull-Rom spline through `outline.points`. Centripetal parameterisation keeps the curve from looping or overshooting at tight corners. The spline is sampled into a closed polyline about every metre.

Every point on the map can then ask its **signed distance** to that polyline: negative inside the pit, positive outside, zero on the rim. Most of quarrygen is written in terms of this one number, so every level and every edge of the pit is an offset of the same shape. The distance field is evaluated tile by tile (32 m tiles), so a whole 1 km map is cheap.

## 2. Bare pit heights

The terrace profile turns the signed distance into a height: ground outside, the upper face, the level shelf, the lower face and the flat floor. The hillside tilts the ground and the rim. Edge noise moves the edges and roughens the faces. See [Terrace Profile](Terrace-Profile).

The result is a height for every vertex of the map, at 1 m spacing, held as a `(rows, columns)` NumPy array with row 0 at y = 0.

## 3. Roads

The road network is laid out on the bare pit: the rim road round the pit, the entrance road in from the map edge, the shelf loop along the shelf, the entrance and floor ramps down the two faces, and the short links that join each ramp to the road above or below it. Each road is then carved into the heights in a fixed order, and each later road leaves the footprints of earlier roads alone. See [Roads and Ramps](Roads-and-Ramps).

Every road also gives a **surface area**: its name, its surface and a mask of the vertices it covers.

## 4. Features and climb lanes

The features are added on top of the carved heights in a fixed order: lobe hollow, scree collapse, spoil heaps, start pad, rock garden, climb lanes, safety berm, outer berm. The two berms are cut away where roads and lanes cross them. Each feature returns its own surface areas. See [Features and Climb Lanes](Features-and-Climb-Lanes).

These are the **final heights**. Everything after this point reads them but doesn't change them.

## 5. Surfaces, forest and anchors

- **Surface map:** each vertex starts with its terrace zone's default surface. Then every feature area and every road area paints over it, in that order, so roads win.
- **Forest mask:** trees may grow outside the rim road, away from roads, berms, the trail and the viewpoints.
- **Trail and fences:** the forest trail and one fence line per viewpoint, lifted onto the final heights as 3D polylines.
- **Anchors:** named positions and headings for each practice area, placed on the final heights. Climb starts and course starts are checked for flat ground.
- **Benchmark route:** waypoints along roads, the trail and named anchors.

See [Surfaces, Forest and Anchors](Surfaces-Forest-and-Anchors).

## 6. Build file

`to_json` writes everything as plain JSON: nested lists for the grids, objects for anchors and polylines. See [Build File](Build-File).

## Grids and spacing

All grids share one vertex grid: `round(width / spacing) + 1` columns and `round(depth / spacing) + 1` rows, spread evenly from 0 to the map's width and depth. When the map size is a whole number of spacings, vertex `(row, column)` is at `x = column × spacing`, `y = row × spacing`. The CLI always uses 1 m. Grid stages are vectorised with NumPy, and the large ones work on windows of the map round each feature instead of the whole map.

## Determinism

- The noise is a hash-based value noise seeded from the layout, with no global random state.
- Every list in the layout is processed in file order.
- The output is written with a fixed key order and `\n` line endings.

Two builds of one layout are byte-identical.
