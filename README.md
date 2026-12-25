# suiteguard

[![Python CI](https://github.com/isaac-cf-wong/suiteguard/actions/workflows/ci.yml/badge.svg)](https://github.com/isaac-cf-wong/suiteguard/actions/workflows/ci.yml)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/isaac-cf-wong/suiteguard/main.svg)](https://results.pre-commit.ci/latest/github/isaac-cf-wong/suiteguard/main)
[![Documentation Status](https://github.com/isaac-cf-wong/suiteguard/actions/workflows/documentation.yml/badge.svg)](https://isaac-cf-wong.github.io/suiteguard/)
[![codecov](https://codecov.io/gh/isaac-cf-wong/suiteguard/graph/badge.svg?token=7150E24K9D)](https://codecov.io/gh/isaac-cf-wong/suiteguard)
[![PyPI Version](https://img.shields.io/pypi/v/suiteguard)](https://pypi.org/project/suiteguard/)
[![Python Versions](https://img.shields.io/pypi/pyversions/suiteguard)](https://pypi.org/project/suiteguard/)
[![License](https://img.shields.io/badge/License-BSD_3--Clause-blue.svg)](LICENSE)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![SPEC 0 — Minimum Supported Dependencies](https://img.shields.io/badge/SPEC-0-green?labelColor=%23004811&color=%235CA038)](https://scientific-python.org/specs/spec-0000/)

Keep a pull request from quietly weakening the tests that judge it.

A test suite protects a project only while nobody loosens it, and the pull
request that breaks something can also edit the test that would have caught it.
suiteguard judges a pull request by the rules of its base branch, with three
checks:

- **`spec`** fails when the pull request weakens a test or a checker setting
  without saying so, or does it together with a code change.
- **`base-tests`** fails when a test that passes on the base branch fails, is
  skipped or does not run against the pull request's code, whatever the pull
  request did to that test.
- **`coverage`** fails when a source file's line or branch coverage differs from
  its committed baseline, or a new file is below the floor.

It runs on the Python versions that
[SPEC 0](https://scientific-python.org/specs/spec-0000/) supports, those
released in the last three years, and has no dependencies of its own.
`base-tests` and `coverage` run pytest in environments they build with
[uv](https://docs.astral.sh/uv/), so the project needs a `uv.lock`, and its
tests can run on an older Python than suiteguard does; `coverage` also needs
pytest-cov.

## Set up

Say what each check needs to know in `pyproject.toml`:

```toml
[tool.suiteguard.spec]
src = ["src"]
tests = ["tests"]
record = "tests/spec_changes.toml"

[tool.suiteguard.base-tests]
protected = ["tests"]        # taken from the base branch
plugins = ["pytest_cov"]     # pytest plugins to load; none is loaded by itself
pytest-args = ["--cov=src"]  # passed to pytest; `coverage` needs --cov
sync-args = ["--group", "dev"] # passed to `uv sync`

[tool.suiteguard.coverage]
baseline = "tests/coverage_baseline.json"
floor = 95.0 # per cent of lines and of branches a new file needs
```

`coverage` measures only what `--cov` names, so give it your source directory
here or in the `addopts` of `[tool.pytest.ini_options]`. Loading pytest-cov is
not enough. Branch coverage is off unless you turn it on, with `branch = true`
in `[tool.coverage.run]` or `--cov-branch` next to `--cov`; while it is off,
every file counts as 100 % on branches.

Write the first coverage baseline and commit it:

```shell
uvx suiteguard@0.1.0 coverage update
```

Then add a workflow, `.github/workflows/suiteguard.yml`:

```yaml
name: suiteguard
on: # zizmor: ignore[dangerous-triggers] -- read-only token, no secrets, no cache
    pull_request_target:
        branches: [main]

permissions:
    contents: read

concurrency:
    group: suiteguard-${{ github.event.pull_request.number }}
    cancel-in-progress: true

jobs:
    suiteguard:
        strategy:
            fail-fast: false
            matrix:
                check: [spec, base-tests, coverage]
        runs-on: ubuntu-latest
        timeout-minutes: 30
        steps:
            - uses: isaac-cf-wong/suiteguard@COMMIT # v0.1.0
              with:
                  check: ${{ matrix.check }}
                  python-version: '3.13' # the Python version your tests run on
```

Replace `COMMIT` with the full commit hash of the release that the comment
names. That commit is the version of suiteguard that judges pull requests, and
the only place that names it. Renovate and Dependabot can update the hash and
the comment together.

The action checks out both branches and installs uv itself, so the job needs no
other step. Keep one check per job: `spec` runs nothing from the pull request,
while the other two run its code. To run only some of the checks, shorten the
list.

Once the workflow is on the main branch, make its jobs required there:
`suiteguard (spec)`, `suiteguard (base-tests)` and `suiteguard (coverage)`.

### Why a pull request cannot choose its own judge

- `pull_request_target` runs the workflow as it is on the base branch, so a pull
  request that edits or deletes the workflow is still judged by the old one.
- The commit in that workflow is the suiteguard that runs. The action uses the
  source it comes with and installs no other.
- A pull request that moves the action to another commit, or changes any
  `[tool.suiteguard]` setting, has weakened the checks as far as `spec` is
  concerned, and must declare it. That includes the pull requests of an update
  tool. Version updates of other tools are not reported.

Do not add secrets, a write token or a cache to that workflow:
`pull_request_target` runs the pull request's code in the base repository's
context. The workflow's `zizmor: ignore` comment accepts that trigger for the
[zizmor](https://docs.zizmor.sh/) linter, and is justified only while this
holds.

## Declare a change to the checks

To change behaviour that existing tests pin down, use two pull requests:

1. One that changes no code: it loosens or removes the assertions, and adds an
   entry to the record for each item `spec` reports.
2. One that changes the code and adds tests for the new behaviour.

An entry names the item exactly as the check prints it, with the reason:

```toml
[[change]]
item = "assert-removed: tests/test_grid.py::test_split"
reason = "The split no longer rounds; the new behaviour is pinned by test_split_floor."
```

Entries are only ever added. A project can let some items, such as a suppression
comment on new code, come with code changes once they are declared: see
[Let an item come with code](https://isaac-cf-wong.com/suiteguard/api/spec_check/#let-an-item-come-with-code).
[Spec check](https://isaac-cf-wong.com/suiteguard/api/spec_check/) describes
every kind of item, with what each does and does not see.

## Run the checks locally

Name the release your workflow uses, or the verdict can differ from the one on
GitHub. Check out the base branch in `../base`. Each `--work` directory is
created by the check that is given it and must not exist yet, so remove both
before you run the checks again:

```shell
uvx suiteguard@0.1.0 spec --base ../base --head .
uvx suiteguard@0.1.0 base-tests --base ../base --head . --work ../work-base-tests
uvx suiteguard@0.1.0 coverage check --base ../base --head . --work ../work-coverage
```

`coverage update` rewrites the baseline when coverage has risen.

## Limits

- `base-tests` and `coverage` run the pull request's code as the same user as
  the check. They catch regressions and weakened tests, not code written to
  tamper with its own test run.
- `base-tests` and `coverage` configure pytest from `[tool.pytest.ini_options]`
  alone. Settings in `pytest.ini`, `tox.ini`, `setup.cfg` or pytest 9's
  `[tool.pytest]` are not used.
- `spec` watches the configuration of pytest, coverage, ruff, pyright and mypy.
  The files of any other checker can be listed under `files` in
  `[tool.suiteguard.spec]`; a listed file is not reported when a pull request
  adds it, only when it is changed or removed later.
