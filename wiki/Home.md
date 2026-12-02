# quarrygen

quarrygen lays out an open-pit quarry map for a real-time game from one layout file. One build produces:

- **A height grid**, one height per vertex at 1 m spacing. It holds a terraced pit set into a tilted hillside, the haul roads and ramps carved into it, and the features on top: safety berms, a lobe hollow with water and mud, a scree collapse, spoil heaps, a start pad, climb lanes and an outer berm round the map edge.
- **A surface map**: a surface name for every vertex, such as `Dirt`, `Gravel` or `Rock`. The game decides the names and what each one means.
- **A forest mask**: 1 where trees may grow and 0 where they must not.
- **A forest trail and viewpoint fence lines**, as 3D polylines on the ground.
- **Named anchors**: a position, height and yaw for every practice area start and gate, the entrance boom gate, the free-roam start, the viewpoints, and a benchmark route.

All of it is written to one plain JSON **build file** that an engine-side script reads without NumPy.

```
quarry_layout.json  ──►  quarrygen build  ──►  quarry_build.json
  outline, terrace,      (pure Python,         heights, surfaces,
  roads, features,        NumPy)               forest mask, trail,
  climbs, surfaces,                            fences, anchors,
  forest, anchors                              benchmark route
```

quarrygen is a generic tool. A game includes it as a git submodule and keeps its own layout file in the game repository. quarrygen never stores game data and never refers to a path inside a game repository. Every path is passed in as an argument.

## Where to start

| If you want to… | Read |
|---|---|
| Install quarrygen | [Installation](Installation) |
| Build your first quarry in five minutes | [Quick Start](Quick-Start) |
| Look up a command or an option | [CLI Reference](CLI-Reference) |
| Understand the layout file's conventions and sections | [Layout File](Layout-File) |
| Look up every layout field | [Layout Parameters](Layout-Parameters) |
| Make a common change, such as adding a climb lane | [Layout Recipes](Layout-Recipes) |
| Understand what happens during a build | [How It Works](How-It-Works) |
| See how the pit's heights are made | [Terrace Profile](Terrace-Profile) |
| See how roads and ramps are laid out and carved | [Roads and Ramps](Roads-and-Ramps) |
| See how berms, heaps, scree and climb lanes are shaped | [Features and Climb Lanes](Features-and-Climb-Lanes) |
| See how surfaces, the forest mask and anchors are placed | [Surfaces, Forest and Anchors](Surfaces-Forest-and-Anchors) |
| Read the build file in an engine | [Build File](Build-File) |
| Call quarrygen from Python | [Python API](Python-API) |
| Wire quarrygen into a game repository | [Game Integration](Game-Integration) |
| Fix an error message | [Troubleshooting](Troubleshooting) |
| Work on quarrygen itself | [Architecture](Architecture), [Development](Development) |

## Commands at a glance

```bash
# Check the outline's size, length and area, and its margins to the map edges
poetry run quarrygen outline tests/fixtures/terraced_circle_build_layout.json

# Build the whole quarry into a build file
poetry run quarrygen build tests/fixtures/terraced_circle_build_layout.json quarry_build.json
```

## Dependencies at a glance

| Dependency | Needed for | Version |
|---|---|---|
| Python | Everything | 3.14 (`>=3.14.10,<3.15`) |
| Poetry | Installing and running quarrygen | 2.x |
| NumPy | The generator core | `^2.5.5` (installed by Poetry) |
| Typer | The command-line interface | `^0.29.3` (installed by Poetry) |

quarrygen needs no engine, no Blender and no GPU. The code stays Python 3.11 compatible, so it can also run inside Unreal's bundled Python.
