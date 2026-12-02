# Terrace Profile

The bare pit's heights come from one function of the signed distance to the rim. This page explains that function and the three things that bend it: the shelf width, the hillside and the edge noise. The fields are listed under [`terrace`](Layout-Parameters#terrace), [`hillside`](Layout-Parameters#hillside-optional) and [`edge_noise`](Layout-Parameters#edge_noise-optional).

## The cross-section

Walk in from outside the pit, straight towards its centre. Let `depth` be how far inside the rim you are (minus the signed distance). Along that walk the ground goes through five parts:

```
height
  ▲
  │ ground ──────╮                              rim height = floor + lower + upper
  │              ╲  upper face (face_slope)
  │               ╲
  │                ╰──────── shelf ─────╮       shelf height = floor + lower
  │                                      ╲  lower face (face_slope)
  │                                       ╲
  │                                        ╰──────── floor        floor_height
  └──────────────────────────────────────────────────────────► depth
        0   r                              
            └ upper face starts face_rounding (r) inside the rim
```

| Part | From depth | To depth |
|---|---|---|
| Ground | outside | `r` |
| Upper face | `r` | `r + upper / face_slope` |
| Shelf | end of upper face | `+ shelf width` |
| Lower face | end of shelf | `+ lower / face_slope` |
| Floor | end of lower face | the pit's centre |

`upper` and `lower` are `bench_heights[0]` and `bench_heights[1]`, and `r` is `face_rounding`.

The height is:

```
height = floor_height + upper + lower − upper × U(depth) − lower × L(depth)
```

where `U` and `L` rise from 0 to 1 across the upper and lower faces. Each is a straight ramp smoothed by a box filter `2 r` wide, so each face's top and toe are rounded over `r` metres either side, and the face keeps exactly `face_slope` in its middle. That is why `face_rounding` must be less than half of each face's width, and why the shelf must be at least `2 r` wide: otherwise the roundings would overlap.

With `face_rounding` set to `0` the corners are sharp.

## Shelf width

The shelf is `shelf_width.min` wide everywhere, except near the wide spots. Each wide spot is a bell-shaped bump in the angle round the outline's centroid, centred on `angle_degrees`, with a width of `spread_degrees` (at that distance from the centre the bump has fallen to about 37 %). Near a wide spot the shelf widens towards `shelf_width.max`. Overlapping spots combine without going past `max`.

A wider shelf pushes the lower face and the floor further in, so a wide spot also makes the floor smaller there.

## Hillside

With a `hillside`, the ground and the rim rise at `grade` towards `uphill_direction`. The tilt is a plane through the outline's lowest point in that direction, so:

- at the outline's lowest point the rim is exactly `upper` above the shelf;
- uphill the rim rises, so the upper face is taller and wider there;
- downhill of that point, outside the pit, the ground falls below it.

The shelf and the floor stay level: only the upper bench changes.

## Edge noise

Two layers of 2D value noise, each with its own seed, amplitude and wavelength:

- **`distance`** is added to the signed distance before the profile is applied. That moves every edge at once (rim, shelf lip, toes) by up to `amplitude` metres, in smooth wobbles about `wavelength` metres apart. It is a 2D field over the map, so with a wavelength much larger than a face is wide, the edges of one stretch of wall move by nearly the same amount.
- **`face`** is added to the heights, weighted by `4 f (1 − f)`, where `f` goes from 0 at the top of a face to 1 at its toe. So it is strongest mid-face and zero at the tops, toes, shelf and floor, which stay clean for roads.

The noise is a hash-based value noise with smooth (quintic) interpolation between lattice points. It needs no random state, so the same seed always gives the same pit.

## Terrace coordinate

Other stages need to know where a vertex is on the cross-section. The **terrace coordinate** gives it as one number:

| Coordinate | Where |
|---|---|
| below 0 | outside the pit |
| 0 to 1 | the upper face, including its rounding |
| 1 to 2 | the shelf |
| 2 to 3 | the lower face, including its rounding |
| 3 and above | the floor |

The surface map uses it for the default zones (`outside`, `face`, `shelf`, `floor`). The coordinate includes the distance noise, so the zones follow the wobbling edges.

## Checking it

`heights(layout)` from `quarrygen.services.profile.pit_height_field` returns the bare pit heights with only `terrace` (and optionally `hillside` and `edge_noise`) in the layout. Without noise and hillside, the heights can be checked by hand against the table above. See [Python API](Python-API).
