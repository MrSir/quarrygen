# Layout Parameters

Every field of the layout file, section by section. The conventions (units, origin, angles, faces) are on [Layout File](Layout-File#conventions). The examples come from the test fixture `tests/fixtures/terraced_circle_build_layout.json`.

Rules used in the tables:

| Rule | Meaning |
|---|---|
| number | Any JSON number. |
| > 0 | A number greater than 0. |
| ≥ 0 | A number of at least 0. |
| (a, b) | A number strictly between `a` and `b`. |
| point | A list of two numbers, `[x, y]`. |
| text | A non-empty string. |
| optional | The field may be left out. Every other field in a present section is required. |

## Top level

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `format_version` | whole number, 1 to 2 | `2` | The layout format version. See [Layout File](Layout-File#format-version). |
| `map.size` | two numbers > 0 | `[500.0, 500.0]` | The map's width (x) and depth (y). The height grid has one vertex per metre, so a 500 m map has 501 × 501 vertices. |
| `outline.points` | at least 3 points | | The pit's top rim. The outline is a closed centripetal Catmull-Rom spline that passes through every point in order and closes back to the first. Every point must be inside the map, and no point may repeat the next one. Keep the curve free of self-intersections. |

## `terrace`

The bare pit's height profile across its walls. See [Terrace Profile](Terrace-Profile).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `floor_height` | number | `2.0` | The height of the flat pit floor. |
| `bench_heights` | two numbers > 0 | `[15.0, 12.0]` | The upper bench (rim down to shelf) and the lower bench (shelf down to floor). The shelf is level at `floor_height + bench_heights[1]`, and the rim at the outline's lowest point is `bench_heights[0]` above the shelf. |
| `face_slope` | > 0, at most 5.7 | `1.5` | How steeply both faces fall, rise over run. `5.7` is about 80°. On a 1 m grid a steep face is only a few vertices wide, so its ground texture stretches. |
| `face_rounding` | ≥ 0 | `3.0` | Each face starts this far inside the outline, and its top and toe are rounded over this distance either side. It must be less than half the narrowest face width. |
| `shelf_width.min` | > 0 | `18.0` | The shelf's width away from the wide spots. At least twice `face_rounding`. |
| `shelf_width.max` | > 0 | `21.0` | The shelf's width at the centre of each wide spot. At least `min`. |
| `shelf_width.wide_spots[]` | list | | Places where the shelf widens. Can be empty. |
| `…wide_spots[].angle_degrees` | number | `-90.0` | Where the wide spot is centred, round the outline's centroid. |
| `…wide_spots[].spread_degrees` | > 0 | `25.0` | How far either side of the centre the widening reaches. |
| `…wide_spots[].extra_width` | ≥ 0, optional | `6.0` | Metres added at the centre of this spot, beyond `max`. |

## `hillside` (optional)

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `grade` | ≥ 0 | `0.04` | How steeply the ground and the rim rise towards `uphill_direction`. They rise from zero at the outline's lowest point, so the upper face grows taller uphill. The shelf and the floor stay level. |
| `uphill_direction` | point, not `[0, 0]` | `[0.0, 1.0]` | The uphill direction as a vector. It needn't be unit length. |

Missing means flat ground.

## `edge_noise` (optional)

Two layers of seeded 2D value noise. Both are required when the section is present.

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `distance.seed` | whole number, 0 to 2⁶³ − 1 | `7` | Seed of the noise added to the signed distance, which makes every edge (rim, shelf lip, toe) wander. |
| `distance.amplitude` | ≥ 0 | `3.0` | Its largest offset, in metres. `0` turns it off. |
| `distance.wavelength` | > 0 | `80.0` | Its feature size, in metres. |
| `face.seed` | whole number, 0 to 2⁶³ − 1 | `11` | Seed of the noise added to the heights on the faces only. It fades to zero at the faces' tops and toes. |
| `face.amplitude` | ≥ 0 | `0.4` | Its largest height offset, in metres. |
| `face.wavelength` | > 0 | `10.0` | Its feature size, in metres. |

Missing means no noise.

## `roads`

Five roads, laid out from the bare pit and carved into its heights. See [Roads and Ramps](Roads-and-Ramps).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `surfaces.road` | text | `"Dirt"` | The surface of every road and link. |
| `surfaces.ramp` | text | `"Stones"` | The surface of the two ramps. |
| `crossfall` | [0, 1) | `0.02` | How steeply each road falls from its centreline to each edge (a crown). `0` is flat side to side. |
| `shoulder.width` | > 0 | `4.0` | How far beyond each road edge the shoulder blends back to the terrain. |
| `shoulder.slope` | > 0 | `1.5` | The steepest the shoulder's cut or fill batter may be. |
| `shoulder.cut_slope` | > 0, optional | `4.6` | The steepest cut batter, where the ground rises beside the road. Without it, `shoulder.slope`. Set it to `face_slope` or roads flatten steep walls beside them. |
| `smoothing_length` | > 0 | `30.0` | Over how many metres the ground is smoothed under the rim and entrance roads, so they follow the ground without its bumps. |
| `link_length` | > 0 | `30.0` | The length of each ramp link. |
| `rim_road.width` | > 0 | `8.0` | Width of the closed road round the pit. |
| `rim_road.offset` | > 0 | `18.0` | How far outside the outline its centreline runs. |
| `entrance_road.width` | > 0 | `8.0` | Width of the road in from the map edge. |
| `entrance_road.points` | at least 1 point | `[[250, 0], [252, 60]]` | The road runs from the first point (normally on the map edge) through the others, then to the nearest point of the rim road's centreline. |
| `shelf_loop.width` | > 0 | `8.0` | Width of the closed, level road along the middle of the shelf. |
| `shelf_loop.offset` | number, optional | `-1.5` | Moves the loop off the middle of the shelf. Positive is towards the pit. |
| `shelf_loop.fill_slope` | > 0, optional | `4.6` | The steepest fill batter beside the loop. Without it, `shoulder.slope`. Set it to `face_slope` where the loop runs close to the lip of a steep wall. |
| `shelf_loop.detours[]` | list, optional | | Places where the loop moves further, each with `angle_degrees`, `spread_degrees` (> 0) and `offset`, for example round the foot of a climb lane. |
| `entrance_ramp` | ramp | | The ramp down the upper face, from the rim to the shelf. |
| `floor_ramp` | ramp | | The ramp down the lower face, from the shelf to the floor. |

Each ramp has these fields:

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `width` | > 0 | `10.0` | Ramp width. Its links use the same width. |
| `grade` | (0, 1) | `0.09` | How steeply the ramp falls along its length. |
| `start_angle_degrees` | number | `-80.0` | The ramp starts at the top of its face at the outline point nearest this angle. |
| `direction` | `"clockwise"` or `"counterclockwise"` | `"clockwise"` | Which way round the wall the ramp runs as it goes down. |
| `face_offset` | number | `5.0` | How far outwards the centreline is moved from the line where the bare face is as high as the ramp. Positive moves it into the wall, so the ramp sits in a cut. Negative moves it out over the drop, so it sits on a fill. |

The optional `ramp_bench` gives both ramps and their links room for rock walls. See [Roads and Ramps](Roads-and-Ramps#benches).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `wall_verge` | 0 to 10 | `3.5` | Extra level ground between the road and the wall above it. |
| `edge_verge` | 0 to 10 | `0.5` | Extra level ground between the road and the drop. |
| `fill_slope` | (0, 5.7) | `4.6` | Slope of the fill below the bench. Set it to `face_slope` when walls are built in front of it. |

## `features`

Added to the heights after the roads, in this order: lobe hollow, scree collapse, spoil heaps, start pad, rock garden, rubble slopes, climb lanes, safety berm, outer berm. All are required when the section is present, except `rock_garden` and `rubble_slopes`. See [Features and Climb Lanes](Features-and-Climb-Lanes).

### `safety_berm`

A bump along the rim and along the shelf's outer lip.

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `height` | > 0 | `1.5` | Bump height. |
| `width` | > 0 | `8.0` | Bump width. |
| `max_slope` | > 0 | `0.6` | The steepest the bump may be. Its steepest slope is π × height / width, which must be at most this, so the berm stays rideable. |
| `rim_offset` | number | `-4.5` | How far past the rim edge, towards the pit, the bump's centre is. Negative moves it back from the edge. |
| `lip_offset` | number | `2.0` | The same, for the shelf's outer lip (the top of the lower face). |
| `gap_taper` | > 0 | `2.0` | Over how many metres the bump rises back to full height either side of a gap. |
| `ramp_taper` | > 0, optional | `gap_taper` | Over how many metres the bump rises back where a ramp crosses the edge at ground level. |
| `surface` | text | `"LooseDirt"` | The berm's surface. |

### `lobe_hollow`

A shallow bowl that holds water and mud.

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `centre` | point | `[275.0, 215.0]` | Bowl centre. |
| `radius` | > 0 | `15.0` | Bowl radius. |
| `depth` | > 0 | `1.5` | Bowl depth at the centre. |
| `water_radius` | > 0, less than `radius` | `6.0` | The water area's radius. |
| `mud_width` | > 0 | `6.0` | Width of the mud ring round the water. |
| `surfaces.water` | text | `"MudDeep"` | Surface of the water area, named `lobe_hollow_water`. |
| `surfaces.mud` | text | `"MudShallow"` | Surface of the mud ring, named `lobe_hollow_mud`. |

### `scree_collapse`

A stretch of one face that has slumped into a fan of loose rock.

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `angle_degrees` | number | `0.0` | Where along the wall, round the outline's centroid. |
| `face` | `"upper"` or `"lower"` | `"lower"` | Which face collapses. |
| `top_width` | > 0 | `14.0` | Length of the stretch of the face's top edge that falls. |
| `slope` | > 0 | `0.75` | How steeply the scree falls to the face's toe height. |
| `fan_spread` | ≥ 0 | `0.5` | How many metres the fan widens either side for every metre down. |
| `blend` | > 0 | `3.0` | Over how many metres the fan's sides blend into the face. |
| `surface` | text | `"Gravel"` | The scree's surface. |

### `spoil_heaps`

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `surface` | text | `"LooseDirt"` | The surface of every heap. |
| `rounding` | ≥ 0 | `1.5` | Over how many metres each heap's top and toe are rounded. |
| `heaps[]` | at least 1 | | The heaps. |
| `heaps[].name` | text | `"pick_up_heap"` | The heap's area name. `anchors.pick_up.heap` refers to it. |
| `heaps[].centre` | point | `[215.0, 255.0]` | Heap centre. |
| `heaps[].height` | > 0 | `4.0` | Height above the ground at the centre. |
| `heaps[].top_radius` | ≥ 0 | `3.0` | Radius of the flat top. |
| `heaps[].slope` | > 0 | `0.7` | How steeply the sides fall to the ground. |
| `heaps[].long_side` | optional | | A gentler side, used for the pick-up exercise. |
| `…long_side.angle_degrees` | number | `0.0` | The direction of the long side from the heap's centre. |
| `…long_side.spread_degrees` | (0, 180) | `35.0` | Over how many degrees either side it blends back to `slope`. |
| `…long_side.slope` | > 0 | `0.25` | The long side's slope. Its fall line is a straight run at this slope. |

### `start_pad`

A level pad.

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `centre` | point | `[235.0, 225.0]` | Pad centre. The pad is levelled at the height found here. |
| `radius` | > 0 | `6.0` | Pad radius. |
| `blend` | > 0 | `3.0` | Over how many metres it blends back to the terrain. |
| `surface` | text | `"HardDirt"` | The pad's surface. |

### `rock_garden` (optional)

A ditch with four sloped sides in the pit floor. See [Features and Climb Lanes](Features-and-Climb-Lanes#rock-garden).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `centre` | point | `[200.0, 180.0]` | Ditch centre. Ground level is the height found here. |
| `length` | 4 to 100 | `20.0` | Long side at the rim. |
| `width` | 4 to 100 | `10.0` | Short side at the rim. |
| `angle_degrees` | -180 to 180 | `30.0` | Direction of the long side, from east, counterclockwise. |
| `depth` | 0.1 to 3 | `0.5` | How far the floor is below ground level. |
| `side_width` | at least 1, less than half of the shorter of `length` and `width` | `2.0` | Over how many metres each side falls to the floor. |
| `surface` | text | `"HardDirt"` | The ditch's surface. |

| `boulders` | optional object | | The boulders that fill the ditch. Without it the ditch stays empty. |

The whole rectangle must be on the pit floor.

#### `rock_garden.boulders` (optional)

Boulders of three size classes fill the ditch until a wheel lowered anywhere more than 0.3 m inside the rim touches rock before dirt. See [Features and Climb Lanes](Features-and-Climb-Lanes#boulders).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `seed` | whole number | `7` | The same seed and layout give the same boulders. |
| `pieces` | at least one, unique names | | `name` (mesh name), `half_extents` ([x, y, z] in metres at scale 1, each 0.01 to 100, centred over the mesh's base centre) and `weight` (> 0, how often it is picked). |
| `size` | [min, max], rising, 0.05 to 2 | `[0.1, 0.5]` | Longest extent of a placed boulder in metres. |
| `top` | [lowest, highest], rising, -`depth` to 1 | `[-0.1, 0.2]` | Height of a boulder's top above ground level, in metres. |
| `overlap` | 0 to 0.5 | `0.25` | Largest share of a boulder's width sunk into another. |
| `max_count` | 1 to 20000 | `4000` | Most boulders placed. If a wheel can still reach the dirt then, the build stops with an error that gives the number of gaps. |

### `outer_berm`

A rising band along every map edge that keeps riders on the map.

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `width` | > 0 | `30.0` | Width of the band, measured in from each map edge. |
| `curve_length` | > 0, at most `width` | `10.0` | Over how many metres the slope grows from 0 to `slope`. |
| `slope` | > 0 | `1.2` | The slope after `curve_length`, rising towards the edge. |
| `gap_taper` | > 0 | `30.0` | Over how many metres the berm rises back either side of a road, so the entrance road comes through it. |
| `surface` | text | `"Rock"` | The berm's surface. |

### `rubble_slopes` (optional)

Slopes that can be ridden down with care. See [Features and Climb Lanes](Features-and-Climb-Lanes#rubble-slopes).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `name` | text, unique | `"upper_rubble_slope"` | The area name. The banks get the name plus `_bank`. |
| `angle_degrees` | number | `-171.0` | Where along the wall. |
| `face` | `"upper"` or `"lower"` | `"upper"` | The face it goes down. |
| `edge_offset` | number | `-7.0` | How far past the face's top edge the slope starts. Negative cuts it back into the ground behind. |
| `slope` | (0, 1) | `0.78` | How steeply it falls. |
| `width` | > 0 | `10.0` | Width of the slope between its banks. |
| `foot_radius`, `crest_radius` | ≥ 0 | `10.0`, `6.0` | Radius of the arc at the bottom and the top. |
| `bank_slope` | > 0 | `0.9` | How steeply its sides are cut or filled. |
| `berm_height`, `berm_width` | ≥ 0, > 0 | `0.5`, `4.0` | The low berm behind its crest, in place of the safety berm. |
| `surface` | text | `"Gravel"` | Its surface. |

## `climbs`

Straight lanes up the faces at a set grade. See [Features and Climb Lanes](Features-and-Climb-Lanes#climb-lanes).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `lanes[]` | at least 1, unique names | | The lanes. |
| `lanes[].name` | text | `"main_climb"` | The lane's area name, also the prefix of its anchors. |
| `lanes[].angle_degrees` | number | `40.0` | Where along the wall. The lane runs along the outline's inward normal at the outline point nearest this angle, so it is square to the wall. |
| `lanes[].faces[]` | at least 1, each face once | | The faces the lane climbs. |
| `…faces[].face` | `"upper"` or `"lower"` | `"upper"` | One face. |
| `…faces[].foot_offset` | number | `7.0` | How far past the face's toe the lane's foot is. Positive moves it out onto the ground below, on a fill. |
| `lanes[].grade` | (0, 1) | `0.7` | How steeply the lane climbs. |
| `lanes[].width` | > 0 | `8.0` | Lane width. |
| `lanes[].blend` | > 0 | `3.0` | Over how many metres the lane's sides and ends blend into the terrain. |
| `lanes[].run_out` | ≥ 0 | `6.0` | Length of the level stretch at the top of each face. |
| `lanes[].run_in` | ≥ 0 | `12.0` | How far past the lowest foot the `<lane>_start` anchor is. |
| `lanes[].surface` | text | `"LooseDirt"` | The lane's surface. |
| `lanes[].foot_radius` | ≥ 0, optional | `30.0` | Radius of the arc at the foot of each slope. `0` is a sharp corner. |
| `lanes[].crest_radius` | ≥ 0, optional | `11.0` | Radius of the arc at the top of each slope. |
| `lanes[].bank_slope` | > 0, optional | `0.9` | How steeply the fill either side of the lane falls. Without it the sides blend over `blend`. |

## `surfaces`

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `names` | 1 to 256 texts, unique | `["Dirt", "Stones", …]` | Every surface name the game knows. The surface grid stores an index into this list for every vertex. |
| `zones.outside` | one of `names` | `"Grass"` | The default surface outside the pit. |
| `zones.face` | one of `names` | `"Rock"` | The default surface on both faces. |
| `zones.shelf` | one of `names` | `"Gravel"` | The default surface on the shelf. |
| `zones.floor` | one of `names` | `"HardDirt"` | The default surface on the floor. |

## `forest`

See [Surfaces, Forest and Anchors](Surfaces-Forest-and-Anchors#forest-mask).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `road_clearance` | ≥ 0 | `4.0` | No trees within this distance of a road footprint or either berm. |
| `trail.width` | > 0 | `1.5` | Trail width. The carved and painted flat is never narrower than 1.42 grid spacings either side. |
| `trail.clearance` | ≥ 0 | `1.5` | Extra tree-free space either side of the trail and of each viewpoint spur. |
| `trail.points` | at least 2 points | | The trail's route: it curves through every point, so add points either side of a line to make it weave. quarrygen adds a point at each end on the rim road, so the trail leaves and rejoins it. |
| `trail.surface` | one of `surfaces.names` | `"Dirt"` | Surface painted along the trail and its spurs. |
| `trail.max_grade` | between 0 and 1 | `0.15` | The trail is never carved steeper than this. |
| `trail.blend` | > 0 | `1.5` | Width over which the carved trail meets the ground. |
| `viewpoints[]` | list, unique names | | Lookouts on the rim. Can be empty. |
| `viewpoints[].name` | text | `"west_viewpoint"` | Its anchor name. |
| `viewpoints[].angle_degrees` | number | `150.0` | Where along the rim. |
| `viewpoints[].radius` | > 0 | `8.0` | No trees within this distance of the viewpoint. |
| `viewpoints[].fence_length` | > 0 | `12.0` | Length of its fence line along the rim. The viewpoint sits at the fence's middle. |
| `viewpoints[].fence_offset` | number | `4.5` | How far back from the rim edge the fence line runs. |
| `viewpoints[].sign_distance` | > 0 | `9.5` | How far from the rim point towards the trail the sign anchor is. |
| `viewpoints[].sign_offset` | number | `1.8` | How far to the left of that line the sign anchor is. |

## `walls` (optional)

Read by `quarrygen walls`; `build` only lists the section names. The README explains how the sections are made.

| Field | Range | Meaning |
|---|---|---|
| `seed` | whole number | Seeds the relief and the crest. |
| `section_length` | 10-60 | Length wanted; each run between two gaps is cut into equal sections nearest to it. |
| `spacing` | 0.1-2 | Largest grid cell. The grid is rounded up to whole 64-cell blocks. |
| `stand_off` | 0-10 | Least distance in front of the terrain face. |
| `back_depth` | 0.1-10 | How far the back lies behind the terrain face. |
| `foot_depth` | 0-10 | How far the wall reaches below the toe. |
| `crest_noise` | 0-1 | The top stands 0 to twice this above the lip. |
| `crest_drop` | 0-1 | How much lower the back edge of the top is, on top of `crest_break`. |
| `crest_break` | 0-1 | How deep missing blocks reach below the top edge. 0 leaves the edge whole. |
| `crest_block` | 0.2-30 | Average length of a missing block along the wall. |
| `triangles` | 4 falling counts | Triangles of LOD0 to LOD3. |
| `depth` | > 0, at most 3 | Average relief depth; the relief is at most twice as deep. |
| `blasted.bed_height`, `block_width`, `facet_size` | 0.2-30 | Average sizes of the beds, blocks and fracture facets. |
| `sawn.step_height`, `sawn.block_width` | 0.2-30 | Height of one sawn step, and the length of one block along it. |
| `weathered.lump_size` | 0.2-30 | Size of the largest rounded lumps. |
| `style_blend` | 0.1-60 | Metres over which two styles blend. |
| `style_zones` | list | `style` (`sawn` or `weathered`), `face`, `angle_degrees` (the middle, round the outline's centroid) and `length` in metres. The rest is blasted. |
| `clearance` | 0-10 | Metres a gap reaches past the ramp, lane or slope that needs it. |
| `end_taper` | 0-60 | Metres over which a wall sinks into the terrain at a gap. |
| `end_tuck` | 0-10, at least 0.1 below `back_depth` | How far behind the terrain the end lies. |

A wall must be 1-40 m high. At a run end, its height plus `foot_depth` minus `end_tuck` must be at least `crest_drop` + 0.1 m, and away from the ends also `crest_break` more. An edge that bends too tightly for the relief depth stops with an error.

## `rocks` (optional)

Boulder and rubble piles at the toe of both faces, round chosen spoil heaps and loose on the floor. Needs `anchors` and `forest`.

| Field | Meaning |
|---|---|
| `seed` | The same seed and layout give the same rocks |
| `pieces` | List of `name` (mesh name), `size` (its longest extent in metres, at most 1000; the centres of two rocks stay at least half their two sizes apart, and a rock without room is left out) and `weight` (how often it is picked) |
| `clearance` | Metres every rock keeps from roads, ramps, the trail and viewpoints |
| `area_clearance` | Metres every rock keeps from climb lanes, rubble slopes, the start pad, the rock garden, the lobe hollow, course and pick-up lines and anchors |
| `sink` | Share of its size (0-1) a rock is pushed below the lowest ground under it |
| `scale_jitter` | Random scale variation, a fraction below 1 |
| `tilt_degrees` | Largest random pitch and roll, at most 45 |
| `toe_piles` | `pieces` (the piece names a toe pile may use); `spacing` between piles along the toe, at least 1 m; `rocks_per_pile` (`min`, `max`); `length` of a pile along the face; `standoff` from the toe line; `depth` it spreads further out |
| `heap_piles` | `heaps` (spoil heap names), `piles` per heap, `rocks_per_pile`, `radius` of a pile |
| `floor_rocks` | Single rocks scattered on the pit floor |
| `foot_rubble` | Optional, needs `walls`. Rocks lying against the foot of the walls: `pieces` (names); `coverage`, the share (0-1) of the wall length with rubble; `stretch`, the length of one stretch of rubble plus the clean gap after it, at least 1 m; `rocks_per_metre` (0-20) inside a stretch, varied by 40 % from one stretch to the next; `depth` the rubble spreads out from the rock |

A rock that would break a clearance or has no room beside its neighbours is dropped, so a pile can hold fewer than `min` rocks and a stretch of `foot_rubble` fewer than `rocks_per_metre` gives. A rock's footprint radius is taken as 0.71 of its scaled size.

## `anchors`

See [Surfaces, Forest and Anchors](Surfaces-Forest-and-Anchors#anchors).

| Field | Rule | Example | Meaning |
|---|---|---|---|
| `start_max_slope` | > 0 | `0.05` | Each climb lane start and each course's first point must stand on ground no steeper than this, or the build fails. |
| `entrance.boom_gate` | ≥ 0 | `20.0` | The `boom_gate` anchor's distance along the entrance road from its first point. |
| `entrance.free_roam_start` | ≥ 0 | `40.0` | The `free_roam_start` anchor's distance along the entrance road. |
| `courses[]` | list, unique names | | Practice courses. Can be empty. |
| `courses[].name` | text | `"balance"` | Course name, the prefix of its anchors. |
| `courses[].points[]` | at least 2, unique names | | The course's points, in order. |
| `…points[].name` | text | `"start"` | Point name. The anchor is `<course>_<point>`. |
| `…points[].position` | point | `[235.0, 225.0]` | Point position. |
| `pick_up.name` | text | `"pick_up"` | Prefix of the pick-up anchors. |
| `pick_up.heap` | text | `"pick_up_heap"` | The spoil heap the exercise uses. It must exist and have a `long_side`. |
| `pick_up.distance` | ≥ 0 | `6.0` | How far from the heap's centre, along the long side, the start is. |
| `pick_up.exit_gate` | point | `[240.0, 260.0]` | Where the exit gate is. |
| `benchmark_route.spacing` | > 0 | `20.0` | About how far apart the route's waypoints are. |
| `benchmark_route.legs[]` | at least 1 | | The route, leg by leg. |

A leg is one of two kinds:

| Leg | Fields | Meaning |
|---|---|---|
| Path leg | `path` (text), `to` (point, optional), `direction` (optional) | Follows a road, by its name in the road network (`rim_road`, `entrance_road`, `shelf_loop`, `entrance_ramp`, `floor_ramp`, `entrance_ramp_top_link`, `entrance_ramp_foot_link`, `floor_ramp_top_link`), or the forest `trail`. It starts at the path point nearest where the route has got to (the path's start, for the first leg) and ends at the path point nearest `to`. Without `to`, it goes to the far end of an open path, or once round a closed one. `direction` picks the way round a closed road; without it, the road's own order is used. |
| Anchors leg | `anchors` (list of texts) | Goes straight through the named anchors, in order. They can be any anchor the build makes. |
