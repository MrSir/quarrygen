# Development

How to work on quarrygen itself: set up, check, test, and how CI, releases and this wiki are published. The design is on [Architecture](Architecture).

## Setup

```bash
git clone <quarrygen repository url> quarrygen
cd quarrygen
poetry install
```

This installs the runtime dependencies and the `dev` group: `ruff`, `mypy`, `pytest`, `pytest-cov` and `pytest-mock`.

## Checks

```bash
poetry run ruff check
poetry run ruff format --check
poetry run mypy
```

| Tool | Configured in `pyproject.toml` |
|---|---|
| ruff | Python 3.11 target, 120-character lines, preview on. Rules `E`, `F`, `I`, `W`, `ARG`, `A`, `COM`, `C4`, `PIE`, `T20`, `PT`, ignoring `PT001` and `COM812`. Covers `src/` and `tests/`. |
| mypy | Python 3.11, `disallow_untyped_defs`, `disallow_incomplete_defs`, `warn_unused_ignores`. Covers `src/` and `tests/`. |

## Tests

```bash
poetry run pytest tests
```

On Windows, add `--basetemp <private folder>` if pytest can't use its default temp folder.

| Folder | What |
|---|---|
| `tests/unit/quarrygen/` | Unit tests. Mirrors `src/quarrygen/`: the tests for `services/roads/road_carver.py` are in `tests/unit/quarrygen/services/roads/test_road_carver.py`. |
| `tests/integration/quarrygen/` | Integration tests, with the same mirror layout. They run real stages on the fixture layouts, including full builds. |
| `tests/fixtures/` | Small fixture layouts: a plain circle, a rounded rectangle, and terraced circles with roads, features, and every section (`terraced_circle_build_layout.json`). |
| `tests/conftest.py` | Shared fixtures. Check the `conftest.py` files from a test's folder up to `tests/` before adding a new one. |
| `tests/constants.py` | Test-only constants, separate from production constants. |
| `tests/feature_survey.py`, `tests/road_survey.py`, `tests/signed_distance_reference.py` | Measuring helpers for tests, such as slopes along a line and a brute-force signed distance to compare against. |

The full build fixture takes about 15 seconds to build. Integration tests that need it share one build per session through a session-scoped fixture.

### Test rules

These come from `CLAUDE.md` and apply to every test:

- Tests are written in a different session from the code they test.
- All code that can be tested is tested.
- Tests use only this repository's fixtures, never a game's layout. Tests of one game's quarry live in that game's repository.
- **Unit tests** mock the methods of collaborating classes. **Integration tests** mock only the lowest level.
- Plain pytest functions, no test classes and no `unittest`.
- Mock only with `mocker: pytest_mock.MockerFixture`, never with `monkeypatch`. Assign every `mocker.patch(...)` to a variable and assert on it. Use `mocker.MagicMock`, not `Mock` or `create_autospec`. Patch names where the module under test looks them up.
- Assertions are written `assert expected == actual`. Use `is` and `is not` for booleans and `None`. Compare float arrays with `numpy.testing` or `pytest.approx`.
- Use `pytest.mark.parametrize` for cases that differ only in their inputs. Parametrized arguments come before fixtures and are type-hinted.
- Each test covers a single method.

Example:

```python
import numpy as np
import pytest

from quarrygen.services.geometry.falloff import cosine_falloff


@pytest.mark.parametrize(("fraction", "expected"), [(0.0, 1.0), (0.5, 0.5), (1.0, 0.0), (2.0, 0.0)])
def test_cosine_falloff(fraction: float, expected: float) -> None:
    assert expected == pytest.approx(cosine_falloff(np.array([fraction]))[0])
```

## Code rules

These come from `CLAUDE.md` and apply to production and test code alike:

- No comments or docstrings, and no file-name header comments.
- Early returns instead of deep nesting and `else`.
- Call short functions where they are needed instead of storing them in explanatory variables.
- Object-oriented, SOLID, one responsibility per method. Dependencies come in through constructors, and a module-level function may wire the defaults.
- Every shared constant is defined once, in `src/quarrygen/constants.py` (generic values only) or `src/quarrygen/units.py` (unit conversions). Numbers that describe one quarry belong in that game's layout file.
- Every function is fully type-annotated.
- Import by full package path (`from quarrygen.services.roads.road import Road`). Never edit `sys.path`.
- `services/` never imports `unreal` or `bpy`. NumPy is allowed there; Typer only in `cli/`.
- Python 3.11 compatible: no `type X = …`, no PEP 695 generics.
- No game data and no paths into a game repository.

## Continuous integration

`.github/workflows/ci.yml` runs on pushes and pull requests to `main`, as five parallel jobs:

| Job | Command |
|---|---|
| `lint` | `poetry run ruff check` |
| `format` | `poetry run ruff format --check` |
| `typecheck` | `poetry run mypy` |
| `tests-unit` | `poetry run pytest ./tests/unit --cov=quarrygen …`, then upload coverage and test results to Codecov with the `unit` flag |
| `tests-integration` | `poetry run pytest ./tests/integration --cov=quarrygen …`, then upload with the `integration` flag |

Every job uses the composite action `.github/actions/setup-poetry`. It installs Python 3.14 and Poetry 2.3.3, restores `.venv` from a cache keyed on `poetry.lock` and `pyproject.toml`, and runs `poetry install` on a cache miss.

`codecov.yml` sets coverage targets of 75 % for the `unit` flag and 65 % for the `integration` flag. The Codecov uploads need a `CODECOV_TOKEN` repository secret.

Two more workflows run on pushes to `main`:

- `release.yml` creates a GitHub release when the head commit message starts with `MAJOR`, `MINOR` or `PATCH`, bumping that part of the latest release tag.
- `wiki.yml` copies `wiki/` to the repository's GitHub wiki when `wiki/` changes.

## Editing this wiki

The wiki's source is the `wiki/` folder of the repository. Edit the pages there, in the same change as the code they describe, and `wiki.yml` publishes them when the change reaches `main`. Edits made in GitHub's wiki editor are overwritten by the next publish.

- One Markdown file per page. The file name is the page name, with hyphens for spaces: `Layout-Parameters.md` is the page "Layout Parameters".
- Link between pages by page name, without `.md`: `[Layout Parameters](Layout-Parameters)`, or `[Layout Parameters](Layout-Parameters#roads)` for a section.
- `_Sidebar.md` and `_Footer.md` are shown on every page. Add a new page to the sidebar.
- The GitHub wiki must have been created once (with any first page) before the workflow can push to it.

When you change the layout format, the build file, an error message or a command, update the matching wiki page and the README together.

## Contributing

The maintainer handles version control. Changes reach games when the maintainer updates the submodule pointer in each game repository. See [Game Integration](Game-Integration#updating-quarrygen).
