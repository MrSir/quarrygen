# Installation

quarrygen is a Poetry-managed Python package with a pure-Python core. It needs no engine, no Blender and no GPU.

## Requirements

| Requirement | Version | Notes |
|---|---|---|
| Python | `>=3.14.10,<3.15` | Set in `pyproject.toml`. |
| Poetry | 2.x | CI uses 2.3.3. |
| OS | macOS, Linux, Windows | Anything that runs Python 3.14 and NumPy. |

### Runtime Python packages

| Package | Why |
|---|---|
| `numpy` | Every grid (heights, distances, masks, surface indices) is a NumPy array. Used by `services/`. |
| `typer` | The command-line interface (`quarrygen` command). Used by `cli/` only. |

### Development packages

Poetry installs these too, in the `dev` group: `ruff`, `mypy`, `pytest`, `pytest-cov`, `pytest-mock`. See [Development](Development).

## 1. Install Python 3.14 and Poetry

Install Python 3.14 any way you like, for example with [pyenv](https://github.com/pyenv/pyenv) or from python.org. Then install Poetry:

```bash
pipx install poetry
poetry --version
```

## 2. Install quarrygen

```bash
git clone <quarrygen repository url> quarrygen
cd quarrygen
poetry install
```

`poetry.toml` sets `virtualenvs.in-project = true`, so the environment is created in `./.venv`.

If Poetry picks the wrong interpreter, point it at Python 3.14 first:

```bash
poetry env use python3.14
poetry install
```

## 3. Check that it works

`outline` reads a layout file and prints its outline's size. It takes a second:

```bash
poetry run quarrygen outline tests/fixtures/terraced_circle_build_layout.json
```

```
map 500.0 x 500.0 m
outline 16 control points, 640 polyline segments
length 628.1 m, area 31397 m2
bounding box 200.0 x 200.0 m, from (150.0, 150.0) to (350.0, 350.0)
edge margins west 150.0, east 150.0, south 150.0, north 150.0 m
```

Then run a full build of the same fixture. It takes about 15 seconds on the 500 m fixture map:

```bash
poetry run quarrygen build tests/fixtures/terraced_circle_build_layout.json quarry_build.json
```

```
wrote quarry_build.json
```

Continue with the [Quick Start](Quick-Start).

## Running from another folder

From a game repository that holds quarrygen as a submodule, run it through `poetry -P`:

```bash
poetry -P tools/quarrygen install
poetry -P tools/quarrygen run quarrygen outline path/to/quarry_layout.json
```

`-P` (`--project`, Poetry 2.0+) uses quarrygen's environment without changing your current directory, so relative paths are resolved against the folder you are in. See [Game Integration](Game-Integration).

## Running inside Unreal's Python

The code in `src/quarrygen/services/` stays Python 3.11 compatible, so an engine-side script can import it, as long as NumPy is available in that Python. Most games don't need this: the usual route is to run `quarrygen build` in the Poetry environment and read the [Build File](Build-File), which is plain JSON, from the engine.
