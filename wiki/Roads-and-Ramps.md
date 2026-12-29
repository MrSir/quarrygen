# Roads and Ramps

The road network is laid out on the bare pit heights and then carved into them. This page explains where each road goes and how it is cut into the ground. The fields are listed under [`roads`](Layout-Parameters#roads).

## The roads

| Road | Name in the network | Shape | Height along it |
|---|---|---|---|
| Rim road | `rim_road` | Closed loop, `rim_road.offset` metres outside the outline everywhere | Follows the ground, smoothed over `smoothing_length` |
| Entrance road | `entrance_road` | From its first point through the others, then to the nearest point of the rim road's centreline | Follows the ground, smoothed over `smoothing_length` |
| Shelf loop | `shelf_loop` | Closed loop along the middle of the shelf, moved by `shelf_loop.offset` and `detours` | Level, at the shelf height |
| Entrance ramp | `entrance_ramp` | Down the upper face, from the rim to the shelf | Falls at the ramp's `grade` |
| Floor ramp | `floor_ramp` | Down the lower face, from the shelf to the floor | Falls at the ramp's `grade` |
| Entrance ramp top link | `entrance_ramp_top_link` | Joins the rim road to the entrance ramp's top | Straight grade between the two |
| Entrance ramp foot link | `entrance_ramp_foot_link` | Joins the entrance ramp's foot to the shelf loop | Straight grade between the two |
| Floor ramp top link | `floor_ramp_top_link` | Joins the shelf loop to the floor ramp's top | Straight grade between the two |

The floor ramp has no foot link: it ends on the open floor.

These names are the ones a benchmark route's path legs use, and the ones the build gives each road's surface area.

## Normal lines

Roads round the pit are built on **normal lines**: straight lines through each sample of the outline polyline, square to the rim. A position on the wall is then "normal line `i`, `offset` metres along it" (negative offsets point outwards). This gives every ring road and ramp the same smooth curvature as the rim itself, and it makes "the point on the wall nearest angle θ" well defined: the normal line whose outline point is nearest that direction from the outline's centroid.

## Ramps

A ramp is laid out like this:

1. **Start.** Find the outline point nearest `start_angle_degrees`. That is where the ramp leaves the top of its face.
2. **Face lines.** Along up to half the outline from there, in the ramp's `direction`, find where the face's top and toe are on each normal line.
3. **Contour.** The ramp falls at `grade` from the face's top height to its toe height. On each normal line, find where the bare face is exactly as high as the ramp should be there, and move that point `face_offset` metres outwards. This is repeated a few times, because the length along the ramp depends on where its centreline ends up.
4. **Length.** The ramp is `(top height − toe height) / grade` metres long. If half the outline doesn't give that much wall, the build stops with `<ramp>: needs <length> m of wall, the outline gives <available> m`.

A positive `face_offset` pushes the centreline into the wall, so the ramp is cut in and the uphill side is a cut slope. A negative one pushes it out over the drop, so the ramp stands on a fill.

### Links

Each link is `link_length` long and as wide as its ramp. It runs along the wall and blends, with a smooth S-curve, from the line of the road it leaves to the line of the road it joins. Its height changes at a straight grade between the two roads' heights at its ends.

- The **top link** runs back along the wall from the ramp's top to the road above (the rim road for the entrance ramp, the shelf loop for the floor ramp).
- The **foot link** runs on past the entrance ramp's foot to the shelf loop.

### Benches

With `roads.ramp_bench`, a ramp and its links are carved together as one bench: the road, a verge on the wall side and a verge on the open side. Three things follow the bench's edges:

- **Walls.** A ramp crosses its face, so the cut above it grows from nothing to the full height while the fill below it shrinks. The face's line therefore becomes one open line that passes the ramp twice: it starts as the cut wall at the ramp's top, goes round the pit and ends as the wall below the ramp. Walls lower than 1 m are left out.
- **Safety berm.** It stands behind the cut edge instead of the bare one, and fades in from the point where the cut is 1 m deep.
- **Surface.** The verges get the ramp's surface.

The bends where a bench leaves the face must be wide enough for the relief of the walls. If `quarrygen walls` says that a wall folds over itself, raise `link_length`.

## Carving

Every road has a centreline, a width, a surface and a height along its centreline. Carving a road changes the heights near it in three bands:

```
     terrain                                               terrain
  ────────╮                                           ╭────────
           ╲ batter   shoulder │   road (crowned)   │ shoulder
            ╲─────────────────┤════════════════════├──────────
                              edge     centre     edge
```

- **Road.** Level side to side apart from a crown: the surface falls at `crossfall` from the centreline to each edge.
- **Shoulder.** Beyond each edge, the ground blends back to the terrain over `shoulder.width`. A linear blend takes up a small step at the edge (at most 5 % of the shoulder width).
- **Batter.** Whatever the blend can't take up is taken up by a cut or fill slope at `shoulder.slope`, never steeper than that or than the terrain beside it. Where the ground rises beside the road, `shoulder.cut_slope` replaces that slope if it is given, so a road can run beside a steep wall without flattening it. `shelf_loop.fill_slope` does the same for the ground that falls beside the shelf loop: without it, a loop close to the lip of a steep wall leaves a bank of fill standing against that wall. So a road along a face sits in a cut on its uphill side and on a fill on its downhill side.

Roads are carved in this order: entrance road, rim road, shelf loop, the links, then the ramps. Once a road is carved, its footprint is **protected**: a later road's shoulders and batters leave it alone, though the later road's own surface still wins where the two overlap. That is how junctions stay clean: the rim road isn't dug up by the entrance road's shoulders, and a link meets the road above it without a step.

Where a later road's batter would reach a protected road, it steepens before it gets there: next to that road the changed ground is at most as steep as the later road's steepest cut or fill slope, so the batter meets the road's edge without a sheer drop. If the two roads are too close for that slope, the remaining step stands at the later road's edge.

## Surface areas

Each road also gives a `SurfaceArea`: its name, its surface (`roads.surfaces.road` for roads and links, `roads.surfaces.ramp` for the two ramps) and a mask of the vertices within half its width of the centreline, between its ends. In the surface map, road areas are painted last, roads first and ramps after them, so ramps win at the junctions and every road wins over every feature.

The road footprints are also used later:

- the safety and outer berms are cut away over them;
- climb lanes leave them unchanged and blend back to them;
- the forest mask keeps trees `forest.road_clearance` away from them.

## From Python

```python
from quarrygen.services.layout.layout_file import load_layout
from quarrygen.services.roads.road_network import heights_with_roads, road_areas, road_network

layout = load_layout("quarry_layout.json")
network = road_network(layout)
carved = heights_with_roads(layout)
areas = road_areas(network, carved.shape)
```

See [Python API](Python-API).
