---
title: Base tests
description: The base branch's tests pass against the pull request's code.
---

A pull request can change its own tests. This check judges the pull request's
code with the tests as they are on the base branch instead, so a regression
fails here whatever the pull request did to its tests.

It passes only if:

- pytest exits with status 0 against the code under test;
- no test fails or errors there;
- every test that passes on the base branch also passes there. One that is
  skipped, deselected or never collected fails the check, however that came
  about.

A run that ends early fails the check as well, because its report is missing or
incomplete.

Every test file of the base branch must have results on the base branch itself,
or nothing vouches for it. The exception is a file that pytest deselects tests
of, because of the `-m` or `-k` in the base branch's settings, say: those tests
are not part of this check, and the output names each file left out that way. A
file that `--ignore` keeps from being collected still fails.

## How it works

1. **The base branch's tests run against the base branch's own code**, as a
   reference. The report is read, and its outcomes kept in memory, before any
   code under test runs, so nothing that code does can change what it is
   compared with.
2. **A work tree is built from the code under test**, normally the pull request
   merged into the base branch. Every protected directory is replaced with the
   base branch's copy.
3. **The tests run there**, and the outcomes are compared.

In the work tree:

- Files that the pull request only _adds_ under a protected directory are kept,
  so new tests run too, in addition to the base tests and never instead of them.
- No `conftest.py` is taken from the code under test, under a protected
  directory or in any directory above one, since its hooks would apply to the
  base tests too.

The trees have no version-control metadata. A project that reads its version
from it with setuptools-scm, hatch-vcs or uv-dynamic-versioning is built as
version 0.0.0, unless `SETUPTOOLS_SCM_PRETEND_VERSION` or
`UV_DYNAMIC_VERSIONING_BYPASS` is set.

In both runs, pytest is configured from the base branch's
`[tool.pytest.ini_options]`. Plugin autoloading is switched off, so only the
plugins named in the base branch's `[tool.suiteguard.base-tests]` table load.

## Configure it

The settings come from the base branch's `pyproject.toml`:

```toml
[tool.suiteguard.base-tests]
protected = ["tests"]
plugins = ["pytest_cov", "pytest_mock"]
sync-args = ["--group", "dev"]
pytest-args = []
```

| Setting       | Default     | Meaning                                           |
| ------------- | ----------- | ------------------------------------------------- |
| `protected`   | `["tests"]` | directories replaced by the base branch's copy    |
| `plugins`     | `[]`        | pytest plugins to load; no other plugin is loaded |
| `sync-args`   | `[]`        | extra arguments to `uv sync`                      |
| `pytest-args` | `[]`        | extra arguments to pytest                         |

A long suite can run in parallel with
[pytest-xdist](https://pytest-xdist.readthedocs.io/), if it is among the
project's development dependencies: add `"xdist.plugin"` to `plugins` and
`["-n", "4", "--dist", "worksteal"]` to `pytest-args`. The coverage check uses
both as well.

pytest's own settings are read from `[tool.pytest.ini_options]` only, not from
`pytest.ini`, `tox.ini`, `setup.cfg` or pytest 9's `[tool.pytest]`.

## Run it

```shell
suiteguard base-tests --work <new dir> \
    --base <base checkout> --head <checkout under test>
```

The trees are built and run with [uv](https://docs.astral.sh/uv/), which must be
installed. The work directory receives two of them, `reference` (the base
branch) and `candidate` (the code under test), each with its own environment and
JUnit report.

## What it does not guard against

Code under test that tampers with its own test run, or with this check. It runs
as the same user, so it could, for example, write a JUnit report of its own and
end the process, or signal or alter this process.
