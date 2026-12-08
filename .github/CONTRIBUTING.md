# Contributing to DataSemver

Thanks for taking the time to help. This document covers how to get the project running
locally, what a good patch looks like, and how changes get reviewed. Everyone taking part
is expected to follow the [Code of Conduct](.github/CODE_OF_CONDUCT.md).

## Development setup

```bash
git clone https://github.com/IzanVil/datasemver.git
cd datasemver
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

The editable install puts the `datasemver` command on your PATH, so a change in the source
tree is picked up on the next run. Verify the setup:

```bash
datasemver diff tests/fixtures/old.csv tests/fixtures/new.csv
pytest
```

Python 3.10 or newer is required. CI runs the suite on Linux across every supported version
and on macOS and Windows at both ends of the range, because this library reads files, sniffs
line endings and shells out to git, and those differ by platform. `.gitattributes` pins text
files to LF so a Windows checkout does not rewrite the fixtures and leave the suite measuring
the clone. Development dependencies are declared in the `dev` extra
of `pyproject.toml`, and `requirements/` mirrors the extras for the plain `pip install -r`
workflow: `base.txt` is what the library needs to run and matches `dependencies` exactly,
`dev.txt` adds the test and release tooling, and `web.txt` and `sql.txt` the two optional
sources.

## What happens to a pull request

`main` is protected. A change reaches it through a pull request, and the pull request cannot
merge until the suite passes on every supported platform: Linux across Python 3.10 to 3.14,
and macOS and Windows at both ends of that range, plus the lint, format and type checks.
Eleven checks in total, and the branch has to be up to date with `main` before it merges, so
what CI proved is what lands.

No approving review is required, because a project with one maintainer would deadlock on a
rule nobody could satisfy — GitHub does not let anyone approve their own pull request. What
the rule does guarantee is that nothing merges red, that `main` cannot be force-pushed or
deleted, and that an open review comment has to be resolved rather than scrolled past.

Merging is the maintainer's. A fork cannot merge into this repository whatever its branch
protection says: a fork is a copy, and integrating anything here needs write access that
forking does not grant. Opening the pull request is the contribution; landing it is a
separate act.

## Running the tests

```bash
pytest                      # whole suite
pytest tests/test_rules.py  # a single module
pytest -k rename -v         # a single behaviour
pytest -q --tb=short        # quieter output while iterating
```

Coverage runs by default: `pytest` measures `datasemver` and `web`, prints the missing
lines and writes `coverage.xml`. The run fails below 85%; it currently sits above 99%.

```bash
pytest --cov-report=html    # browsable report in htmlcov/
pytest --no-cov             # skip the measurement while iterating
pytest -m "not web"         # skip the dashboard tests
```

The dashboard tests import `web`, which is not an installed package; `pythonpath = ["."]`
in `pyproject.toml` puts the repository root on the path so both `pytest` and
`python -m pytest` find it.

The suite is fast and hermetic: no network, no fixtures written outside `tmp_path`, and no
environment read without `monkeypatch.setenv`, which is how the tests for the
`DATASEMVER_CSV_DELIMITER` override keep the rest of the run untouched. Keep it that way.
Dataset fixtures live in `tests/fixtures/` and are shared through the fixtures declared in
`tests/conftest.py`; prefer building small dataframes inline when a test needs a specific
shape, and only add a file fixture when the format itself is under test. The Parquet
fixtures hold the same rows as `old.csv` and `new.csv`, which is what lets the suite assert
that both formats produce identical reports; regenerate them with
`pandas.DataFrame.to_parquet` if the CSV pair ever changes.

## README captures

The six images in both READMEs are screenshots of real windows: a terminal running the
command, and a browser on the dashboard, each with its frame and title bar. Nothing
regenerates them, so retake one by hand whenever the output it shows changes, and keep the
rest of the set alike: an English locale, a prompt that is a bare `$` with no user, host or
path, the window's frame in the shot, a terminal wide enough that no table wraps, and a screen
scaled to 200%, so each image has twice the pixels it is shown at and stays sharp on a
high-density display.

| Image | Run in | Command |
| --- | --- | --- |
| `cli-diff.png` | the repository root | `datasemver diff tests/fixtures/old.csv tests/fixtures/new.csv` |
| `cli-delimiter.png` | `docs/captures/` | `datasemver diff ventas_v1.csv ventas_v2.csv --current-version 1.4.2` |
| `cli-rules.png` | anywhere | `datasemver rules` |
| `cli-dvc.png` | the DVC repository below | `datasemver dvc --rev HEAD^` |

`docs/captures/` holds the semicolon-delimited pair, where every `importe` also contains a
comma. `cli-dvc.png` needs a throwaway repository in which DVC tracks two revisions of that
pair, with the version sidecar recorded in the first:

```bash
mkdir -p /tmp/dvc-demo/data && cd /tmp/dvc-demo
git init -q -b main && dvc init -q
cp <repo>/docs/captures/ventas_v1.csv data/ventas.csv
dvc add -q data/ventas.csv && echo 1.4.2 > data/ventas.csv.version
git add -A && git commit -qm "ventas 1.4.2"
cp <repo>/docs/captures/ventas_v2.csv data/ventas.csv
dvc add -q data/ventas.csv && git add -A && git commit -qm "new sales channel"
```

The dashboard images are the page at 1120 CSS pixels wide, served as the README says, after
comparing `tests/fixtures/old.csv` with `new.csv` at current version `1.4.2`, with no key and
no rules file: the comparison `cli-diff.png` shows. `dashboard-report.png` runs from the top
of the page to the end of the changes table, and `dashboard-columns.png` from the column
table to the end of the changelog entry.

Each image goes in `docs/assets/` under the same name, and the READMEs show it at half its
pixel width, or at 880 if that is wider. Check that its `alt` text, in both READMEs, still describes
what the new image shows. The images are referenced by absolute URL and kept out of the sdist.

## Checks

Four gates run in CI and all four run locally:

```bash
pytest                 # 190 tests, coverage floor 85%
ruff check .           # lint
ruff format --check .  # formatting
mypy                   # types
```

Coverage is measured on every run and the floor of 85% is enforced by `pyproject.toml`, so
a run that drops below it fails whether or not anything is reporting the number elsewhere.

Publishing that number to Codecov is optional and currently off: the workflow skips the
upload unless a `CODECOV_TOKEN` repository secret exists. To turn it on, connect the
repository at codecov.io, then `gh secret set CODECOV_TOKEN`. Until then there is no badge,
because a badge reading "unknown" claims less than nothing.

`ruff format .` writes the changes rather than reporting them. Markdown is excluded from
both ruff commands: the Python blocks inside the READMEs are aligned for reading, not to a
formatter's rules.

Everything the style section below asks for is checked by one of these, which is the point
of having them. Two deliberate exceptions live in `pyproject.toml`: `File(...)` and
`Form(...)` in a parameter default are how FastAPI declares uploads rather than a mutable
default by mistake, and the two `scripts/capture_*.py` are left out of coverage because
covering a script that drives a headless browser would mean asserting against a mocked browser.

## Code style

- **PEP 8**, 100 character lines, four space indentation.
- **Type hints on every function signature**, including tests where they clarify intent.
  Modules use `from __future__ import annotations`.
- **Docstrings on public functions, classes and modules**, one sentence in the imperative
  mood. No inline commentary restating what the code says; if a block needs explaining,
  the explanation belongs in the docstring or in a better name.
- **Models are pydantic**. Anything that crosses a module boundary or reaches the JSON
  output is declared in `datasemver/core/models.py`.
- **No new runtime dependencies** without discussing it in an issue first. The current set
  is `pandas`, `pyarrow`, `pydantic`, `pyyaml`, `typer` and `rich`.
- Private helpers are prefixed with `_` and stay at the bottom of the module.

If you use formatters or linters, `ruff format` and `ruff check` with a 100 character line
length match the existing code. They are not enforced in CI yet.

## Adding a new detection

Most contributions fall into this shape. The path through the code is:

1. Add the case to `ChangeType` in `datasemver/core/models.py`.
2. Emit the `Change` from `datasemver/core/differ.py`, including the metrics a threshold
   rule would need. Add a threshold to `DiffConfig` rather than hardcoding a number.
3. Map it to a severity in `datasemver/rules/default_rules.yaml`, and register the metric
   in `THRESHOLD_RULES` in `datasemver/rules/engine.py` if it takes a limit.
4. Document it in `docs/rules.md`.
5. Cover it in `tests/test_differ.py` and, if it changes the resulting bump, in
   `tests/test_analyzer.py`.

Detections should be quiet by default: a rule that fires on every dataset is noise, and
noise is what makes the bump untrustworthy.

## The site

<https://izanvil.github.io/datasemver/> is served from the `gh-pages` branch, which shares
no history with `main`. The page is a marketing surface and this branch is a Python package;
keeping the composition of one out of the tree of the other is the whole reason for the
split.

```bash
git fetch origin gh-pages
git worktree add ../datasemver-site gh-pages
```

The page carries its own copies of the images it shows, in `img/` on that branch, so it
does not change when a capture here does. Copy a retaken image across when the page should
show it too.

## Actions and dependencies

Every action is pinned to a commit SHA, with the version it corresponds to in a trailing
comment:

```yaml
uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7
```

A tag is a movable pointer: whoever controls `v7` controls what runs in CI, and the code
that runs there can read the repository and, in the publish workflow, mint a token the
index will accept. A SHA cannot move. Dependabot advances the pins and the comments together every Monday, so
they stay current rather than merely frozen, and it raises the dependency floors in
`pyproject.toml` when an advisory lands against one.

If you add a step, pin it the same way:

```bash
gh api repos/<owner>/<action>/commits/<tag> --jq .sha
```

## Releasing

Releases are built and published by
[`.github/workflows/publish.yml`](.github/workflows/publish.yml). The flow is:

1. Bump the version in `pyproject.toml` and `datasemver/__init__.py`; both must match, and
   move the `Unreleased` section of `CHANGELOG.md` under the new version.
2. Commit, then tag: `git tag -a v0.1.0 -m "DataSemver 0.1.0"` and push the tag.
3. Publish a GitHub release pointing at that tag. The workflow builds the sdist and the
   wheel, checks the metadata with `twine`, refuses to continue when the tag and the
   version in `pyproject.toml` disagree, installs the wheel in a clean environment to
   confirm the `datasemver` command works, and uploads to PyPI.

Running it by hand from the Actions tab publishes to TestPyPI by default, and to PyPI when
the `pypi` target is chosen.

There is no API token to store. Both indexes authenticate the workflow through Trusted
Publishing: the job mints a short-lived OpenID Connect token that says which repository,
which workflow file and which environment it came from, and the index checks that against
what it was told to expect. Nothing long-lived exists to leak, rotate or scope.

Each index is configured once, under **Publishing** in the project settings:

| Field | PyPI | TestPyPI |
| --- | --- | --- |
| Owner | `IzanVil` | `IzanVil` |
| Repository | `datasemver` | `datasemver` |
| Workflow | `publish.yml` | `publish.yml` |
| Environment | `pypi` | `testpypi` |

The environment name is part of what the index verifies, so the `environment:` blocks in
the workflow are load-bearing rather than decorative. `id-token: write` is granted to the
two publish jobs only; the build job stays read-only.

Building locally, which is worth doing before tagging:

```bash
pip install build twine
python -m build
python -m twine check dist/*

python -m venv /tmp/verify
/tmp/verify/bin/pip install dist/datasemver-*.whl
/tmp/verify/bin/datasemver --help
```

`MANIFEST.in` decides what lands in the sdist: the package, its bundled rules, the docs,
the example rule profiles and the test suite. The dashboard under `web/`, the sample
`datasets/` and the CI helper in `scripts/` are deliberately left out, since they are part
of the repository rather than of the library.

## Reporting issues

Open an issue with the [bug report](.github/ISSUE_TEMPLATE/bug_report.md) or
[feature request](.github/ISSUE_TEMPLATE/feature_request.md) template. For a bug, the most
useful report contains:

- The exact command, including the flags.
- The bump you got and the bump you expected.
- A minimal pair of datasets that reproduces it, or the `--json` output with anything
  sensitive removed.
- Versions: `datasemver --help` works, `python --version`, `pip show pandas pydantic`.

Never attach real production data. A handful of synthetic rows that shows the same shape is
both safer and easier to debug.

## Pull requests

1. Fork the repository and branch from `main`, e.g. `feat/detect-primary-key-change`.
2. Keep the change focused. Unrelated refactors belong in their own pull request.
3. Add tests next to the module you touched, and update the documentation the change
   affects (`README.md`, `docs/rules.md`).
4. Run `pytest` before pushing. A red suite will not be reviewed.
5. Write commit messages in the imperative mood: `add rename detection for numeric
   columns`, not `added` or `adds`.
6. Fill in the [pull request template](.github/PULL_REQUEST_TEMPLATE.md), and say
   explicitly whether the change alters the bump produced for an existing dataset pair.

Review is usually a couple of rounds of comments. Anything that changes the classification
of existing data is a breaking change for users and will be scrutinised accordingly, so
motivate it in the description.
