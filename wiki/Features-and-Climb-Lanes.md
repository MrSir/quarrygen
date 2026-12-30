# Features and Climb Lanes

Features are added to the carved heights after the roads. They give the pit its practice areas and its safety edges. The fields are listed under [`features`](Layout-Parameters#features) and [`climbs`](Layout-Parameters#climbs).

## Order

Features are applied in a fixed order, each on the heights left by the one before:

1. Lobe hollow
2. Scree collapse
3. Spoil heaps
4. Start pad
5. Rock garden
6. Rubble slopes, then climb lanes, each in the order listed
7. Safety berm
8. Outer berm

The berms come last, so they can be cut away over everything a rider must be able to cross: road footprints and climb lanes.

Each feature also returns its **surface areas** (name, surface, mask). They are painted onto the surface map after the terrace zones and before the roads.

| Feature | Area names |
|---|---|
| Lobe hollow | `lobe_hollow_water`, `lobe_hollow_mud` |
| Scree collapse | `scree_collapse` |
| Spoil heaps | each heap's `name` |
| Start pad | `start_pad` |
| Rock garden | `rock_garden` |
| Climb lanes | each lane's `name` |
| Safety berm | `safety_berm` |
| Outer berm | `outer_berm` |

Most shapes blend into the terrain with a **cosine falloff**, `0.5 × (1 + cos(π t))`, which falls from 1 to 0 as `t` goes from 0 to 1 with zero slope at both ends, so there is no crease where a feature meets the ground.

## Lobe hollow

A cosine bowl `depth` deep with radius `radius`, centred on `centre`, lowered into whatever ground is there. Within `water_radius` of the centre is the water area. The ring from there out to `water_radius + mud_width` is the mud area. `water_radius` must be less than `radius`.

quarrygen only shapes the ground and marks the areas. Placing a water plane and choosing mud physics is the game's job.

## Scree collapse

A stretch `top_width` long of one face's top edge has slumped:

- The stretch is centred on the outline point nearest `angle_degrees`, on the `face` named.
- From that edge the scree falls at `slope` down to the face's toe height. It cuts into the face's rounded top and fills over its lower part and the ground below.
- The fan widens by `fan_spread` metres either side for every metre down.
- Its sides blend into the face over a further `blend` metres.

The safety berm is cut away over the scree's stretch of edge, so the top of the scree is open.

## Spoil heaps

Each heap is a flat top of radius `top_radius` at `height` above the ground at its centre, with sides falling at `slope` to the ground. The top edge and the toe are rounded over `rounding`.

A `long_side` replaces the side slope round `angle_degrees` with its own gentler `slope`, blended back to the normal slope over `spread_degrees` either side. Along the middle of the long side the fall line is a straight run at that slope, which is what the pick-up exercise needs.

## Start pad

All heights within `radius` of `centre` are set to the height at the centre, and blend back to the terrain over `blend`. Use it under a course's first point, so that the start passes the flat-ground check.

## Rock garden

A rectangular ditch `length` by `width` at the rim, centred on `centre`, with its long side pointing at `angle_degrees` (from east, counterclockwise). Ground level is the height at the centre. From the rim the ground falls in a straight slope over `side_width`, on all four sides, to a level floor `depth` below ground level, so each side's slope is `depth / side_width`. Ground outside the rectangle doesn't change. Where the ground inside isn't level, the sides run from the ground there to the same floor.

The whole rectangle must be on the pit floor, or the build stops with an error. Loose rocks keep off it, as off the start pad.

### Boulders

With a `boulders` section the ditch is filled with overlapping boulders, each treated as an upright ellipsoid with its piece's half extents, turned by a random yaw. The class limits are shares of the `size` range:

1. Large ones (top 37.5 % of the range) at random points at least 0.8 times their size apart, resting on the ditch.
2. Medium ones (25 to 62.5 % of the range) in the widest openings left, the lowest first, resting on what is there, until 90 % of the area is covered.
3. Small ones (lowest 25 % of the range) wherever a wheel still reaches the dirt, the deepest place first, then in the lowest bare chinks until they are 12 % of all boulders.

A boulder whose top would leave the `top` range is raised, or sunk into the ground, until it fits. So a boulder can hang over the ditch floor, hidden by its neighbours. Medium and small boulders keep to `overlap`, except a small one that is the only way to close a gap.

The wheel is a disc of 0.34 m radius and 0.09 m width, lowered every 5 cm at 8 headings. A place where it reaches the dirt after `max_count` boulders, or because `top` is below the ground there, stops the build with an error. The boulders are the build's `rock_garden_rocks`, separate from `rocks`.

## Climb lanes

A climb lane is a straight strip `width` wide up one or both faces, at a steady `grade`.

### Where it goes

The lane's line is the outline's inward normal at the outline point nearest `angle_degrees`, so it is square to the wall. Along that line, on each listed face:

```
                           run_out
                     top ┌─────────┐ ← level, at the face's top height
                        ╱
                       ╱  grade
                      ╱
     foot ───────────┘
      ↑
      foot_offset past the face's toe
```

- **Foot.** The lane starts `foot_offset` metres past the face's toe. Positive moves it out onto the ground below, as a fill. Give each face its own offset, so each foot clears the road below it.
- **Slope.** From the foot it climbs at `grade` to the face's top height, cutting into the ground behind the top edge where it needs to.
- **Arcs.** `foot_radius` and `crest_radius` replace the corners at the foot and the top with arcs, tangent to the slope and the level ground. An arc starts `radius × tan(angle / 2)` metres outside its corner. If the arcs of one slope, or of the two slopes of a lane, overlap, the build stops with an error. With a `crest_radius`, the upper slope runs up until its crest meets the hillside behind the edge; if it doesn't within 100 m of the outline, the build stops with an error.
- **Banks.** With a `bank_slope`, the fill either side of the lane falls at that slope, which a lane standing in front of a steep wall needs.
- **Run-out.** At the top it stays level for `run_out` metres.

A lane over two faces leaves the shelf between them as it is. The sides and ends blend into the terrain over `blend` metres.

### Roads and berms

- **Roads win, except over an arc.** Lanes change a road footprint only where the arc of a foot or crest crosses it, because cutting the arc would leave a step. Move the road with `shelf_loop.detours` so it crosses where the arc is low. Where a lane meets a road, it blends back to the road's heights over `blend` metres. That blend is shortened to the room left between the road and the lane's slope, so it always lies in the run-out (or past the foot), and the slope itself keeps its `grade` right to the top. With `blend` metres of room or more, it is the full blend.
- **The safety berm is cut away** over each lane and `blend` metres beyond it, tapering back over the berm's `gap_taper`, so the lane isn't walled off at the rim or the shelf lip.

### Area and anchors

Each lane's surface area is the strip within `width / 2` of its line, from the start of the run-out to the end of the foot, named after the lane. Its side blends are not part of the area; banks have their own, `<lane>_bank`.

Each lane also gives three anchors: `<lane>_start`, `<lane>_start_gate` and `<lane>_top_gate`. See [Surfaces, Forest and Anchors](Surfaces-Forest-and-Anchors#anchors).

## Rubble slopes

A rubble slope is a straight strip `width` wide down one face, square to the wall, for riding down with care. It starts `edge_offset` metres past the face's top edge, falls at `slope` to the face's toe height and is rounded by `crest_radius` and `foot_radius`, like a lane. Where the ground is higher than the slope it is cut, and where it is lower it is filled; both sides stand at `bank_slope`. Behind the crest the cut, and past the foot the fill, stands as steep as the steepest allowed face (5.7) instead, so a slope down one face leaves the other face alone. The safety berm is cut away over it, and a lower one (`berm_height`, `berm_width`) stands just behind the crest.

## Safety berm

A cosine bump `height` high and `width` wide, running along two edges:

- **the rim**, centred `rim_offset` metres past the rim edge towards the pit (negative: back from the edge);
- **the shelf's outer lip** (the top of the lower face), centred `lip_offset` metres past it.

It follows the noisy edges. Its steepest slope is π × height / width, and that must be at most `max_slope`, so the berm stays rideable. Its surface is painted only on the flat side of each edge, never on the face below.

It is zero on every road footprint and rises back to full height over `gap_taper` metres. That leaves gaps where the ramps and links cross the edges. Where a ramp or its top link crosses an edge at ground level (within the berm's `height` of the uncarved ground), it rises over `ramp_taper` metres instead (optional, `gap_taper` when missing), measured straight, so the end of the berm fades out smoothly. It is also cut away over each climb lane and over the scree collapse's stretch of edge, with the same taper.

## Outer berm

Within `width` of every map edge the ground rises towards the edge. Its slope grows from 0 to `slope` over the first `curve_length` metres in from the band's inner side, then stays at `slope` up to the edge. It keeps riders from driving off the map.

Like the safety berm it is cut away over road footprints, tapering back over its `gap_taper`, so the entrance road comes through it.

## From Python

```python
from quarrygen.services.features.features import quarry_heights
from quarrygen.services.layout.layout_file import load_layout

result = quarry_heights(load_layout("quarry_layout.json"))
result.heights            # final heights
[area.name for area in result.areas]   # road areas, then feature areas
```

See [Python API](Python-API).
