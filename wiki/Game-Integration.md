# Game Integration

quarrygen is meant to live inside a game repository as a **git submodule**. The game owns its layout file and decides what the surface names mean. quarrygen owns the code.

## Rules

- quarrygen sits at `tools/quarrygen` in the game repository.
- The layout file stays in the game repository, **never** in quarrygen.
- quarrygen never assumes where game data lives. Every path is passed on the command line.
- The build file is a build product. Regenerate it from the layout; don't edit it by hand.

## Add the submodule

From the game repository root:

```bash
git submodule add <quarrygen repository url> tools/quarrygen
git submodule update --init
poetry -P tools/quarrygen install
```

Teammates cloning the game repository run:

```bash
git clone --recurse-submodules <game repository url>
poetry -P tools/quarrygen install
```

## Suggested layout

```
MyGame/
  tools/
    quarrygen/                submodule
  Art/
    Maps/
      Quarry/
        quarry_layout.json    the layout, under version control
        quarry_build.json     build output, read by the engine import script
  Scripts/
    import_quarry.py          engine-side script that reads the build file
```

Any layout works, because you pass the paths.

## Running from the game repository

```bash
poetry -P tools/quarrygen run quarrygen outline Art/Maps/Quarry/quarry_layout.json
poetry -P tools/quarrygen run quarrygen build Art/Maps/Quarry/quarry_layout.json Art/Maps/Quarry/quarry_build.json
```

`-P` (`--project`, Poetry 2.0+) runs quarrygen's environment without leaving your current directory, so relative paths are resolved against it. `-C` would change the working directory to `tools/quarrygen` as well, and break relative paths.

## Using the build file in an engine

The build file is plain JSON, so an engine-side script reads it with the standard `json` module. A typical import does this:

1. **Terrain.** Turn `heights` into the engine's terrain or heightmap format. Flip the rows if the engine puts north at the top, and scale metres to engine units. See [Build File](Build-File#grids).
2. **Surfaces.** Map each name in `surfaces.names` to a terrain material layer or physical material. Paint one layer per name from `surfaces.indices`.
3. **Forest.** Scatter trees only where `forest_mask` is 1, at whatever density the game wants.
4. **Trail and fences.** Lay a path mesh or decal along `trail`, and a fence or railing along each polyline in `fences`.
5. **Anchors.** Place spawn points, gates and markers at each anchor, converting the position and yaw to engine space. See [Coordinates and headings](Build-File#coordinates-and-headings).
6. **Benchmark route.** Store the waypoints for an automated benchmark run.

Keep the surface names and the anchor names in one place in the game's code, and check them against the build file during import, so a renamed surface or anchor fails loudly instead of silently.

### Unreal Engine

Unreal works in centimetres with Z up, and its yaw turns clockwise seen from above. With north mapped to −Y:

```python
x_cm, y_cm, z_cm = 100.0 * x, -100.0 * y, 100.0 * z
yaw = -yaw_degrees
```

A landscape heightmap needs the heights converted to 16-bit values for the landscape's Z scale, with row 0 at the top (north). The map's size in vertices should match a size Unreal's landscape supports, so choose `map.size` with that in mind.

## Checking a layout in CI

`quarrygen build` needs no GPU and no engine, so a game repository can run it on every pull request. It fails on an invalid layout, an unknown surface, a ramp that doesn't fit or a steep start:

```yaml
- run: pipx install poetry
- run: poetry -P tools/quarrygen install
- run: poetry -P tools/quarrygen run quarrygen build Art/Maps/Quarry/quarry_layout.json quarry_build.json
```

Game-specific checks (a minimum wall steepness, the slope along each climb lane, the surface at each anchor) belong in the game repository's own tests, which can read the build file or call the [Python API](Python-API).

## Updating quarrygen

```bash
cd tools/quarrygen
git pull origin main
poetry install
cd ../..
git add tools/quarrygen
git commit -m "Update quarrygen"
```

The game repository records which quarrygen commit it uses, so every teammate and CI machine builds the same quarry. After updating, rebuild the build file: a new quarrygen version may shape the terrain differently from the same layout.

## Other engines

The build file has no engine-specific content. Any engine that can make terrain from a height grid and read JSON can use it. Map the surfaces, the mask and the anchors as described above.
