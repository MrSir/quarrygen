# quarrygen

![unit](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=unit&label=unit)
![integration](https://img.shields.io/codecov/c/github/MrSir/quarrygen?flag=integration&label=integration)

Lays out an open-pit quarry map from one layout file. The pit's top rim is a closed centripetal Catmull-Rom spline, sampled into a polyline, and every point on the map can ask its signed distance to that outline (negative inside the pit), so later levels and features are offsets of one shape. A terrace profile turns that distance into the heights of a bare pit: ground, rim face, a level shelf, a lower face and a flat floor, set into a tilted hillside, with seeded edge noise. Haul roads and ramps are then laid out along the pit and carved into those heights, and the features (safety berms, a lobe hollow, a scree collapse, spoil heaps, a start pad, climb lanes and an outer berm) are added on top. `build` then puts it all together for an engine: the final heights, a surface name for every vertex, a forest mask, a forest trail with viewpoints, and named anchors for practice areas, the entrance and a benchmark route. Pure Python with NumPy, no engine imports.

The full manual is the [wiki](wiki/Home.md), published to this repository's GitHub wiki.

Agents: load the quarrygen skill in [`.claude/skills/quarrygen/SKILL.md`](.claude/skills/quarrygen/SKILL.md).

## Install
Python 3.14 and Poetry:

```
poetry install
```

## Commands
```
poetry run quarrygen outline <layout.json> [--spacing <metres>]
poetry run quarrygen build <layout.json> <build.json>
poetry run quarrygen walls <layout.json> <relief map folder> <output folder>
poetry run quarrygen relief <mesh.json> <relief map.json> [--spacing <metres>]
```

- `outline` prints the map size, the outline's control point and segment counts, its length and area, its bounding box and its margins to each map edge. `--spacing` is the polyline sample spacing, 1 m by default.
- `build` runs the whole layout at 1 m vertices and writes the result with `to_json` (see Build file below). It needs every section. It takes about a minute on a 1 km map.

Errors print `error: <message>` and exit with 1: a missing file, invalid JSON, a missing or invalid field, or a layout file with a newer format version. Typer's own usage errors (a missing or unknown option) exit with 2.

## Layout file
```
{
  "format_version": 2,
  "map": { "size": [<width m>, <depth m>] },
  "outline": { "points": [[<x m>, <y m>], ...] },
  "terrace": {
    "floor_height": <m>,
    "bench_heights": [<upper bench m>, <lower bench m>],
    "face_slope": <rise over run, at most 5.7>,
    "face_rounding": <m>,
    "shelf_width": {
      "min": <m>, "max": <m>,
      "wide_spots": [{ "angle_degrees": <deg>, "spread_degrees": <deg>, "extra_width": <m, optional> }, ...]
    }
  },
  "hillside": { "grade": <rise over run>, "uphill_direction": [<x>, <y>] },
  "edge_noise": {
    "distance": { "seed": <int>, "amplitude": <m>, "wavelength": <m> },
    "face": { "seed": <int>, "amplitude": <m>, "wavelength": <m> }
  },
  "roads": {
    "surfaces": { "road": "<surface name>", "ramp": "<surface name>" },
    "crossfall": <rise over run>,
    "shoulder": { "width": <m>, "slope": <rise over run>, "cut_slope": <rise over run, optional> },
    "smoothing_length": <m>,
    "link_length": <m>,
    "rim_road": { "width": <m>, "offset": <m> },
    "entrance_road": { "width": <m>, "points": [[<x m>, <y m>], ...] },
    "shelf_loop": {
      "width": <m>, "offset": <m, optional>, "fill_slope": <rise over run, optional>,
      "detours": [{ "angle_degrees": <deg>, "spread_degrees": <deg>, "offset": <m> }, ...] (optional)
    },
    "entrance_ramp": {
      "width": <m>, "grade": <rise over run>, "start_angle_degrees": <deg>,
      "direction": "clockwise" | "counterclockwise", "face_offset": <m>
    },
    "floor_ramp": { ...same fields as entrance_ramp }
  },
  "features": {
    "safety_berm": {
      "height": <m>, "width": <m>, "max_slope": <rise over run>,
      "rim_offset": <m>, "lip_offset": <m>, "gap_taper": <m>, "ramp_taper": <m, optional>, "surface": "<surface name>"
    },
    "lobe_hollow": {
      "centre": [<x m>, <y m>], "radius": <m>, "depth": <m>, "water_radius": <m>, "mud_width": <m>,
      "surfaces": { "water": "<surface name>", "mud": "<surface name>" }
    },
    "scree_collapse": {
      "angle_degrees": <deg>, "face": "upper" | "lower", "top_width": <m>, "slope": <rise over run>,
      "fan_spread": <m per m>, "blend": <m>, "surface": "<surface name>"
    },
    "spoil_heaps": {
      "surface": "<surface name>", "rounding": <m>,
      "heaps": [{
        "name": "<area name>", "centre": [<x m>, <y m>], "height": <m>, "top_radius": <m>, "slope": <rise over run>,
        "long_side": { "angle_degrees": <deg>, "spread_degrees": <deg>, "slope": <rise over run> }
      }, ...]
    },
    "start_pad": { "centre": [<x m>, <y m>], "radius": <m>, "blend": <m>, "surface": "<surface name>" },
    "outer_berm": {
      "width": <m>, "curve_length": <m>, "slope": <rise over run>, "gap_taper": <m>, "surface": "<surface name>"
    },
    "rubble_slopes": [{
      "name": "<area name>", "angle_degrees": <deg>, "face": "upper" | "lower", "edge_offset": <m>,
      "slope": <rise over run>, "width": <m>, "foot_radius": <m>, "crest_radius": <m>, "bank_slope": <rise over run>,
      "berm_height": <m>, "berm_width": <m>, "surface": "<surface name>"
    }, ...] (optional)
  },
  "climbs": {
    "lanes": [{
      "name": "<area name>", "angle_degrees": <deg>,
      "faces": [{ "face": "upper" | "lower", "foot_offset": <m> }, ...],
      "grade": <rise over run>, "width": <m>, "blend": <m>, "run_out": <m>, "run_in": <m>, "surface": "<surface name>",
      "foot_radius": <m, optional>, "crest_radius": <m, optional>, "bank_slope": <rise over run, optional>
    }, ...]
  },
  "surfaces": {
    "names": ["<surface name>", ...],
    "zones": { "outside": "<name>", "face": "<name>", "shelf": "<name>", "floor": "<name>" }
  },
  "forest": {
    "road_clearance": <m>,
    "trail": {
      "width": <m>, "clearance": <m>, "points": [[<x m>, <y m>], ...],
      "surface": "<surface name>", "max_grade": <rise over run>, "blend": <m>
    },
    "viewpoints": [{
      "name": "<anchor name>", "angle_degrees": <deg>, "radius": <m>, "fence_length": <m>, "fence_offset": <m>,
      "sign_distance": <m>, "sign_offset": <m>
    }, ...]
  },
  "walls": {
    "seed": <whole number>, "section_length": <10-60 m>, "spacing": <0.1-2 m>, "stand_off": <m>, "back_depth": <m>,
    "foot_depth": <m>, "crest_noise": <0-1 m>, "crest_drop": <0-1 m>,
    "triangles": [<LOD0>, <LOD1>, <LOD2>, <LOD3>], "collision_tolerance": <m>,
    "blasted": { "depth": <m, at most 3>, "bed_height": <m>, "block_width": <m>, "facet_size": <m> },
    "scanned": { "maps": ["<relief map name>", ...], "patch_size": <m> },
    "sections": [{ "name": "<name>", "face": "upper" | "lower", "index": <n>, "relief": "generated" | "scanned" }, ...]
  },
  "cut_faces": {
    "seed": <whole number>,
    "straight_pieces": [{ "name": "<mesh name>", "weight": <number above 0> }, ...], "in_corner_piece": "<mesh name>", "out_corner_piece": "<mesh name>",
    "piece_width": <m>, "piece_height": <m>, "overlap": <m>,
    "toe_standoff": <m>, "toe_wall_height": <m>, "toe_wall_standoff": <m>, "lip_standoff": <m>, "sink": <m>, "tuck": <m>, "bottom_setback": <m>, "max_hover": <m>, "clearance": <m>,
    "corner_threshold_degrees": <deg>, "yaw_jitter_degrees": <deg>, "lean_jitter_degrees": <deg>, "scale_jitter": <fraction>
  },
  "anchors": {
    "start_max_slope": <rise over run>,
    "entrance": { "boom_gate": <m>, "free_roam_start": <m> },
    "courses": [{ "name": "<area name>", "points": [{ "name": "<point name>", "position": [<x m>, <y m>] }, ...] }, ...],
    "pick_up": { "name": "<area name>", "heap": "<spoil heap name>", "distance": <m>, "exit_gate": [<x m>, <y m>] },
    "benchmark_route": {
      "spacing": <m>,
      "legs": [
        { "path": "<road name>" | "trail", "to": [<x m>, <y m>], "direction": "clockwise" | "counterclockwise" },
        { "anchors": ["<anchor name>", ...] }
      ]
    }
  }
}
```

Coordinates are metres, origin at the map's south-west corner, x east, y north. The outline needs at least 3 points, each inside the map, with no point repeating the next one. The spline passes through every point and closes back to the first.

`terrace`, `hillside`, `edge_noise`, `roads`, `features`, `climbs`, `surfaces`, `forest`, `cut_faces`, `rocks` and `anchors` are optional; heights need `terrace`, roads need `terrace` and `roads`, features need all three (climb lanes are added when `climbs` is there), and `build` needs every section except `cut_faces` and `rocks`.

- `terrace`: the floor is level at `floor_height`; the shelf is level one lower bench above it; the rim is one upper bench above the shelf. Each face starts `face_rounding` metres inside the outline, falls at `face_slope`, and has its top and toe rounded over `face_rounding` metres either side. The rounding must be less than half the narrowest face width, and `shelf_width.min` at least twice the rounding.
- `shelf_width`: the shelf is `min` wide and widens towards `max` at each wide spot, a bump centred on `angle_degrees` (counter-clockwise from east, round the outline's centroid) with a spread of `spread_degrees`. `extra_width` adds more metres at that spot, beyond `max`.
- `hillside`: the ground and the rim rise at `grade` towards `uphill_direction`, from zero at the outline's lowest point, so the upper face grows taller uphill. The shelf and the floor stay level. Missing means flat.
- `edge_noise`: seeded 2D value noise. `distance` is added to the signed distance, so every edge wanders; `face` is added to the heights on the faces only, fading to zero at their tops and toes. Missing means no noise.
- `roads`: five roads are laid out from the bare pit and carved into its heights. Each road is level side to side apart from a crown that falls at `crossfall` from its centreline to each edge. Beyond each edge a shoulder blends back to the terrain over `shoulder.width` and is never steeper than `shoulder.slope` or the terrain beside it: the linear blend takes up a step at the edge of at most 5 % of the shoulder width, and a cut or fill batter at `shoulder.slope` takes up the rest (at `shoulder.cut_slope` where the ground rises, if it is given), so a road on a face sits in a cut on one side and on a fill on the other. Next to a road carved earlier, the batter steepens so that it meets that road's edge without a sheer drop. `surfaces.road` names the surface of every road and link, `surfaces.ramp` that of the two ramps.
  - `rim_road`: a closed road `offset` metres outside the outline, following the ground smoothed over `smoothing_length`.
  - `entrance_road`: from the first point (normally on the map edge) through the others to the nearest point of the rim road's centreline, following the ground smoothed.
  - `shelf_loop`: a closed, level road along the middle of the level shelf, moved `offset` metres towards the pit (negative: towards the wall). Each `detours` entry moves it by its own `offset` round `angle_degrees`, fading over `spread_degrees`. Its optional `fill_slope` replaces `shoulder.slope` where the ground falls beside it.
  - `entrance_ramp`: down the upper face from the rim to the shelf; `floor_ramp`: down the lower face from the shelf to the floor. A ramp starts at the outline point nearest `start_angle_degrees` (round the outline's centroid, counter-clockwise from east) and runs along the wall in `direction`, falling at `grade` from the face's top height to its toe height. Its centreline follows the line where the bare face is as high as the ramp, moved `face_offset` metres outwards (positive: into the wall, so the ramp sits in a cut; negative: out over the drop, so it sits on a fill).
  - Links: a level-ish road of the ramp's width and `link_length` long joins each ramp's top to the road above it (the rim road, or the shelf loop for the floor ramp) and the entrance ramp's foot to the shelf loop.
- `features`: added to the heights after the roads, in this order: lobe hollow, scree collapse, spoil heaps, start pad, rubble slopes, climb lanes, safety berm, outer berm. Each returns its surface areas.
  - `safety_berm`: a cosine bump `height` high and `width` wide along the rim and along the shelf's outer lip (the top of the lower face), following the noisy edges. Its centre is `rim_offset` / `lip_offset` metres past each edge towards the pit (negative: back from the edge). Its steepest slope, pi * height / width, must be at most `max_slope`. It is zero on every road footprint and rises back to full height over `gap_taper` metres, which leaves the gaps where the ramps and links cross. Where a ramp or its top link crosses an edge at ground level (within the berm's `height` of the uncarved ground), it rises over `ramp_taper` metres instead (optional, `gap_taper` when missing), measured straight, so the end of the berm fades out smoothly. It is also cut away within `width / 2` plus that edge's offset of the scree collapse's stretch of edge, with the same taper, so the scree's top is not walled off.
  - `lobe_hollow`: a cosine bowl `depth` deep and `radius` wide round `centre`. Within `water_radius` is the `water` area; the ring from there out to `water_radius + mud_width` is the `mud` area. `water_radius` must be less than `radius`.
  - `scree_collapse`: a stretch `top_width` long of the top edge of one face, centred on the outline point nearest `angle_degrees`, falls at `slope` down to the face's toe height, cutting the face's rounded top and filling over its lower part and the ground below. The fan widens by `fan_spread` metres either side for every metre down, and blends into the face over a further `blend` metres.
  - `spoil_heaps`: each heap has a flat top of `top_radius` and sides falling at `slope` to the ground, with the top and toe rounded over `rounding`. A `long_side` makes the side round `angle_degrees` fall at its own `slope` instead, blended over `spread_degrees` either side, so its fall line there is a straight run at that slope.
  - `start_pad`: the heights within `radius` of `centre` are set to the height at the centre, blending back to the terrain over `blend`.
  - `outer_berm`: within `width` of every map edge the ground rises towards the edge: the slope grows from 0 to `slope` over the first `curve_length` metres and then stays at `slope`. Like the safety berm it is cut away over road footprints, with a `gap_taper`, so the entrance road comes through it.
  - `rubble_slopes`: a straight slope `width` wide down one face, square to the wall. Its top is `edge_offset` metres past the face's top edge (negative: back from it), and it falls at `slope` to the face's toe height, rounded to an arc of `crest_radius` at the top and `foot_radius` at the bottom. Its sides are cut or filled at `bank_slope`. The safety berm is cut away over it, and a low one `berm_height` high and `berm_width` wide stands behind its crest. Areas: the slope's name, and the name plus `_bank` for the sides.
- `climbs`: each lane is a straight strip `width` wide up the wall, along the outline's inward normal at the outline point nearest `angle_degrees` (so it is perpendicular to the wall). On each listed face it climbs at `grade` from its foot, `foot_offset` metres past the face's toe (positive: out onto the ground below, as a fill), to the face's top height, cutting into the ground behind the top edge where needed, then stays level for `run_out` metres. The sides and the ends blend into the terrain over `blend` metres. A lane over two faces leaves the shelf between them as it is. Lanes are added after the start pad and before the safety berm; the berm is cut away over each lane and `blend` beyond it, tapering back over its `gap_taper`. Road footprints are left as they are. The lane blends back to a road over `blend`, shortened to the room left between the road and the lane's slope, so the slope itself keeps its `grade` and the blend lies in the run-out (or past the foot). With a `foot_radius` or `crest_radius` the slope meets the ground in an arc, which is tangent to both, so the lane is longer than its straight part; the arcs run over any road they cross, and a slope too short for its arcs is an error. With a `bank_slope` the fill either side of the lane falls at that slope and gets its own area, the lane's name plus `_bank`. Each lane's area is the strip within `width / 2` of its line, from the start of the run-out to the foot, named after the lane.
- `surfaces`: `names` is the full list of surface names an engine knows; every surface in the layout must be one of them, and the surface grid holds indices into this list. `zones` names the default surface by terrace zone: `outside` the pit, on the `face`s, on the `shelf` and on the `floor`. The surface map applies, in order (later wins): the zones, every feature area (lobe, scree, heaps, start pad, climb lanes, safety berm, outer berm), then every road area (roads, then ramps).
- `walls`: closed rock-wall meshes along the toe and lip of a face, written by `quarrygen walls`, not by `build`. Each loop is cut into equal sections of about `section_length`; `sections` lists the ones to build, by `face`, `index` (from the loop's start) and `relief`.
  - Shape: the surface runs from the toe (`foot_depth` below the ground) to the lip (up to twice `crest_noise` above it), `stand_off` plus the relief in front of the terrain. The back is `back_depth` behind it, its top `crest_drop` lower. The relief depends only on the distance along the wall and the height, so neighbours share their edge vertices exactly.
  - `relief` is `generated` (`blasted`: swells, facets, beds and blocks, on average `depth` deep, at most twice that) or `scanned` (random mirrored patches of the `scanned.maps` relief maps, blended).
  - The surface is a grid finer than `spacing`, reduced by longest-edge bisection to the 4 `triangles` counts (LOD0 to LOD3). A count too low to close the section is exceeded. `collision` is the coarsest such mesh within `collision_tolerance` of LOD0 at every grid point.
  - A section file holds `format_version`, `name`, `lods` and `collision`; each mesh has `vertices` (metres on the map), `normals`, `uvs` (metres along and up the wall) and `triangles` (counter-clockwise from outside).
  - `quarrygen relief` turns a cliff mesh (`vertices` in metres, `triangles`) into a relief map: projected flat from its front, cropped, holes filled, and shapes wider than about 4 m removed.
- `cut_faces`: rock-face pieces laid over both faces. The toe line of each face is walked at `piece_width - overlap`. A piece is tilted back so that its back plane runs from `sink` below the toe to `tuck` below the lip, `toe_standoff` in front of the Landscape at the toe and `lip_standoff` at the lip (negative sits behind it, which closes the slit under the lip); a face longer than about one `piece_height` is covered by a stack, the bottom edge of each upper level tucked `bottom_setback` back so it does not overhang the one below. A span above a ramp starts `bottom_setback` behind the Landscape so its bottom edge is buried, and a side standing more than `max_hover` above the Landscape is trimmed off. A wall turning by at least `corner_threshold_degrees` within one piece takes a corner piece. With `toe_wall_height` above 0 every span that starts at the toe also gets an upright box of that height (the toe wall), its front `toe_wall_standoff` in front of the back plane at the ground, so a face cannot be ridden up; it is in real metres whatever the piece's scale, and is left out where it would touch blocked ground. A span whose footprint, widened by `clearance`, touches a ramp or its links, the scree collapse or a climb lane gets no piece. Mesh names are names only; a piece's origin is at the bottom centre of its back plane. Missing means no pieces.
- `rocks`: seeded boulder piles along both face toes, round the listed spoil heaps and loose on the floor, kept off roads, ramps, climb lanes, the start pad, the lobe hollow, course and pick-up lines and the trail. Fields in the wiki's [Layout Parameters](wiki/Layout-Parameters.md). Missing means no rocks.
- `forest`: the forest mask is 1 where a vertex is farther outside the outline than the rim road's `offset`, and 0 everywhere else. It is also 0 within `road_clearance` of every road footprint and both berms, within `width / 2 + clearance` of the trail and of each viewpoint's spur, and within `radius` of each viewpoint.
  - `trail`: a curve (open centripetal Catmull-Rom spline) through `points`, with an extra point at each end on the rim road's centreline (the point nearest the first and the last point), so it leaves and rejoins the rim road. The route is resampled and smoothed like a road. It is carved into the heights and painted with `surface` across the carve's flat: its height follows the ground but never climbs more steeply than `max_grade`, and meets the roads it crosses at their height. The carve keeps at least `spacing * 1.42` either side of the line at the trail's height, blends back over `blend`, and leaves road footprints and berms alone. Each viewpoint spur is carved and painted the same way, carved up to the first berm it reaches and painted up to the fence. A spur starts at the trail's height and does not reshape the trail's flat. Roads keep their own surface where the trail meets them.
  - `viewpoints`: each is on the rim edge, at the middle of a `fence_length` stretch of the noisy rim centred on the outline point nearest `angle_degrees`. Its spur is a straight line from there to the nearest point of the trail. Its fence line runs `fence_length` along the rim, `fence_offset` metres back from the edge. Its sign anchor `<name>_sign` is `sign_distance` metres from the rim point towards the trail and `sign_offset` metres to the left of that line, facing the trail.
- `anchors`: every anchor has a name, a position with its height from the final heights, and a yaw in degrees counter-clockwise from east (+x).
  - Each climb lane gives `<lane>_start` (on the ground `run_in` metres past its lowest foot), `<lane>_start_gate` (at that foot) and `<lane>_top_gate` (where it reaches the top of its highest face), all facing up the lane.
  - Each course gives `<course>_<point>` for each point, facing the next point (the last faces the same way as the one before).
  - `pick_up` gives `<name>_start` on the named heap's long side, `distance` metres from its centre along the long side's angle and facing across the slope, and `<name>_exit_gate` facing away from the start. The heap needs a `long_side`.
  - `entrance` gives `boom_gate` and `free_roam_start`, that many metres along the entrance road from its first point, facing along it.
  - Each viewpoint gives an anchor of its name at its rim point, facing the pit's centroid.
  - The climb starts and each course's first point must stand on ground no steeper than `start_max_slope`; `build` raises otherwise. The pick-up start is on a slope on purpose and is not checked.
  - `benchmark_route` gives waypoints `benchmark_route_000`, `benchmark_route_001` and so on, about `spacing` metres apart, each facing the next. A path leg follows a road (by its name in the road network) or the `trail`, from the point nearest where the route has got to (the path's start, for the first leg) to the point nearest `to`. Without `to` it goes to the far end of an open path, or once round a closed one. `direction` picks the way round a closed road. An anchors leg goes straight through the named anchors.

## Layout
```
src/quarrygen/
  cli/app.py          Typer CLI: outline, build, walls, relief
  constants.py        shared generic constants
  units.py            unit conversions
  services/<name>/    pure-Python core: geometry, layout, outline, profile, roads, features, climbs, surfaces, forest, faces, walls, anchors, build
```

Python API:

- `quarrygen.services.layout.layout_file`: `load_layout(path) -> QuarryLayout`, `save_layout(layout, path)`, `LayoutReader`, `LayoutWriter`; invalid files raise `LayoutFormatError`.
- `quarrygen.services.outline.outline_sampler`: `sample_outline(points, spacing=1.0)` returns the closed polyline as an `(n + 1, 2)` array whose last vertex repeats the first.
- `quarrygen.services.outline.signed_distance`: `signed_distance(points, polyline)` for any `(..., 2)` array of points, such as a whole map grid; `SignedDistanceField` keeps one polyline for many calls.
- `quarrygen.services.profile.pit_height_field`: `heights(layout, spacing=1.0)` returns the bare-pit heights at the map's vertices as a `(rows, columns)` array, row 0 at y = 0; `pit_height_field(layout)` returns the `PitHeightField` for any `(..., 2)` array of points.
- `quarrygen.services.roads.road_network`: `road_network(layout)` returns the `RoadNetwork` (rim road, entrance road, shelf loop and the two ramps with their links, each a `Road` with a centreline, width, surface and height rule, plus the junctions between them); `heights_with_roads(layout, spacing=1.0)` returns the bare-pit heights with every road carved in; `road_areas(network, shape)` returns each road's footprint on the vertex grid as a `SurfaceArea` (name, surface, mask), roads first and ramps last. `RoadCarver.carve(heights, road, protected)` carves one road and leaves the cells in `protected` (earlier roads' footprints) outside its own footprint untouched.
- `quarrygen.services.features.features`: `quarry_heights(layout, spacing=1.0)` runs the pit, the roads and the features and returns a `FeatureResult` (heights, and the road areas followed by the feature areas); `apply(heights, layout, areas=None, spacing=1.0)` adds the features to carved heights, using the given road areas for the berm gaps (or laying out the roads itself when `areas` is `None`), and returns only the feature areas.
- `quarrygen.services.climbs.climb_lanes`: `climb_lanes(layout)` surveys every lane into a `ClimbLaneGeometry` (its line, and per face a `LaneSection` with the run-out start, top and foot stations along the line and the heights between them); `ClimbLaneFeature` applies one as a feature.
- `quarrygen.services.surfaces.surface_map`: `surface_map(layout, terrace_coordinates, areas)` returns a `SurfaceGrid` (`names`, and `indices` into them per vertex; `name_grid()` gives the names).
- `quarrygen.services.forest.forest_mask`: `ForestPathBuilder` lays out the trail and viewpoints (`ForestPaths`); `ForestMask.evaluate(signed_distances, blocked, paths)` returns the mask as a 0/1 `uint8` grid.
- `quarrygen.services.anchors`: `Anchor(name, x, y, z, yaw_degrees)` in `anchor`; the area, entrance and viewpoint anchor builders in `area_anchors`; `BenchmarkRouteBuilder` in `benchmark_route`.
- `quarrygen.services.build.quarry_build`: `build(layout, spacing=1.0) -> QuarryBuild` with `heights`, `surfaces`, `forest_mask`, `anchors`, `benchmark_route`, `trail` (x, y, z rows) `fences` (one `FenceLine` per viewpoint) and `cut_faces` (`FacePlacement` rows; `yaw_degrees` is the way the piece faces, `pitch_degrees` its tilt back from vertical) and `toe_walls` (`FaceWall` rows: box centre, facing and thickness, width, height) and `rocks` (`RockPlacement` rows). The same layout always gives the same build.
- `quarrygen.services.build.build_file`: `to_json(build, path)` and `load_build(path)`.
- `quarrygen.services.profile.terrace_profile`: `terrace_height(distance, shelf_widths, (upper_bench, lower_bench), face_slope, face_rounding)` maps signed distance to height above the floor; `TerraceProfile` also gives the face weight used by the face noise.

## Build file
`to_json` writes plain JSON that any Python (or other language) can read without NumPy:

```
{
  "format_version": 4,
  "spacing": <m between vertices>,
  "heights": [[<m>, ...], ...],
  "surfaces": { "names": ["<surface name>", ...], "indices": [[<index into names>, ...], ...] },
  "forest_mask": [[0 | 1, ...], ...],
  "anchors": [{ "name": "<name>", "position": [<x m>, <y m>, <z m>], "yaw_degrees": <deg> }, ...],
  "benchmark_route": [<anchor>, ...],
  "trail": [[<x m>, <y m>, <z m>], ...],
  "fences": [{ "name": "<viewpoint name>", "points": [[<x m>, <y m>, <z m>], ...] }, ...],
  "cut_faces": [{ "piece": "<mesh name>", "position": [<x m>, <y m>, <z m>], "yaw_degrees": <deg>, "pitch_degrees": <deg>, "scale": [<x>, <y>, <z>] }, ...],
  "toe_walls": [{ "position": [<x m>, <y m>, <z m>], "yaw_degrees": <deg>, "size": [<thickness m>, <width m>, <height m>] }, ...]
}
```

Grids are row-major, row 0 at y = 0 and column 0 at x = 0, one value per vertex. `load_build` rejects a file whose `format_version` is newer than the installed quarrygen.

The Poetry environment is Python 3.14. The code stays Python 3.11 compatible because it may also run in Unreal's bundled Python.

## Checks
```
poetry run ruff check
poetry run ruff format --check
poetry run mypy
```

## Tests
```
poetry run pytest tests
```

`tests/unit/quarrygen/` and `tests/integration/quarrygen/` mirror `src/quarrygen/`. Fixture layouts live in `tests/fixtures/`. On Windows, add `--basetemp <private folder>` if pytest cannot use its default temp folder.
