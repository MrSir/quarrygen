# quarrygen — agent instructions

quarrygen lays out an open-pit quarry map from one layout file: a closed spline outline, the signed distance to it, a terrace height profile, roads, features (berms, hollows, scree, heaps, pads), climb lanes, a surface map, a forest mask with a trail and viewpoints, and named anchors with a benchmark route. `build` puts them together into one build file an engine reads. It is a pure-Python core with NumPy and no engine imports.

It is a generic tool. A game uses it as a git submodule at `tools/quarrygen` and keeps its own quarry layout file in the game repo. Game data never goes in this repo, and nothing here may point at a path inside a game repo; paths always arrive as arguments.

## Never change git state
Do not run any git command that changes the repository, the index, or the working tree (stage, commit, branch, checkout, merge, rebase, push, pull, fetch, stash, reset, restore, clean, tag). Read-only commands (`git status`, `git diff`, `git log`, `git show`, `git blame`) are allowed. The developer handles version control, then updates the submodule pointer in the game repo.

## Layout
```
src/quarrygen/
  cli/app.py          Typer CLI, a thin adapter (outline, build, walls)
  constants.py        every shared generic constant, defined once
  units.py            unit conversions
  services/<name>/    pure-Python core, grouped by domain: geometry, layout, outline, profile, roads,
                      features, climbs, surfaces, forest, faces, walls, anchors, build
tests/
  unit/quarrygen/         mirrors src/quarrygen/
  integration/quarrygen/  mirrors src/quarrygen/
  fixtures/               small fixture layouts
```
- Import by full package path (`from quarrygen.services.<name>.<module> import ...`). Never edit `sys.path`.
- `services/` never imports `unreal` or `bpy`. NumPy is allowed; grids are NumPy arrays.
- Coordinates are metres on the map, origin at the map's south-west corner, x east, y north. Signed distance is negative inside the outline.

## Layout file
- One JSON file describes one quarry. `services/layout/layout_file.py` reads it into a `QuarryLayout` (`load_layout`) and writes it back (`save_layout`).
- The file carries `format_version`. Raise `LAYOUT_FORMAT_VERSION` in `constants.py` when the format changes incompatibly; a file with a newer version is rejected with a clear error.
- Each feature adds its own section to the file and to `QuarryLayout`, read and written by `services/layout/<name>_section.py`. Numbers that describe one quarry (outline points, bench heights, widths, grades, surface names) go in the layout file, never in `constants.py`.

## Build file
- `services/build/quarry_build.py` `build(layout)` runs every stage and returns a `QuarryBuild`; it needs every layout section. `services/build/build_file.py` writes it (`to_json`) and reads it back (`load_build`).
- The build file is plain JSON (nested lists), so an engine's Python reads it without NumPy. It carries `format_version`; raise `BUILD_FORMAT_VERSION` in `constants.py` when the build format changes incompatibly.
- Surfaces are names only. The layout's `surfaces.names` is the whole list a build may use; the game decides it.

## Python versions
- The Poetry environment is Python 3.14 (`>=3.14.10,<3.15`), managed with Poetry.
- The code may also run inside Unreal's bundled Python (3.11), so it stays Python 3.11 compatible: no `type X = ...` statements and no PEP 695 generics. ruff and mypy target 3.11.
- Runtime dependencies: NumPy in `services/`, Typer only in `cli/`.

## Code rules
- Never add comments or docstrings. Never put a comment naming the file or module at the top of a file.
- Use early returns instead of deep nesting and `else`.
- If a function call is short, call it where it is needed instead of storing it in an explanatory variable.
- Object-oriented design, SOLID. Every method has a single responsibility. Pass dependencies in through constructors; a module-level function may wire the defaults.
- Define each constant once, in `src/quarrygen/constants.py` (generic values only) or `src/quarrygen/units.py` (unit conversions). Test constants go in the tests' own constants module, separate from production constants.
- Every function is fully type-annotated; `poetry run mypy` passes.
- `poetry run ruff check` and `poetry run ruff format --check` pass.
- These rules apply to test code too.

## Test rules
- Never write tests in the same session as the code they test.
- All code that can be tested is tested.
- Everything is tested with pytest in the Poetry environment: `poetry run pytest tests`. On Windows, add `--basetemp` pointing at a private folder if pytest cannot use its default temp folder.
- Tests use only this repo's fixtures (`tests/fixtures/`), never a game's data. Tests of one game's quarry live in that game's repo.
- The `tests/unit` and `tests/integration` trees mirror `src/quarrygen`.
  - **Unit tests** mock everything outside the method or function under test: every function, class and method it calls from another module, whether slow or fast. Only plain data stays real (constants, dataclasses that hold values, NumPy, `tmp_path` files). A module with many collaborators has one fixture that patches all of them. A unit test that takes over 1 s has something unmocked. It never builds terrain, a road network or a quarry.
  - **Integration tests** mock only the lowest level. An expensive result is built once per run, in a session-scoped `conftest.py` fixture that every test shares. `pytest-xdist` runs a session fixture once in each worker, so tests that share one are put in the same `xdist_group` by `tests/conftest.py`. A test that changes only the features of a layout reuses the ground with `CarvedGround` (`tests/carved_ground.py`).
- Write plain pytest functions. Do not use test classes or `unittest`. Mock only with `mocker: pytest_mock.MockerFixture`, never with `monkeypatch`. Assign every `mocker.patch(...)` to a variable and assert on it. Use `mocker.MagicMock`, not `Mock` or `create_autospec`. For properties, use `mocker.patch("full.path.Class.prop", new_callable=mocker.PropertyMock)`. Patch names where the module under test looks them up.
- Before writing new fixtures, check the `conftest.py` files from the test's directory up to `tests/` and reuse what is there.
- Write assertions as `assert expected == actual`. Use `is`/`is not` for booleans and `None`. Use `assert_called_once()` when the call has no arguments. Compare floating-point arrays with `numpy.testing` or `pytest.approx`.
- Use `pytest.mark.parametrize` for cases that differ only in their inputs. Only the values that change go in the parametrize list. Parametrized arguments come before fixtures and must be type-hinted.
- Each test covers a single method.
