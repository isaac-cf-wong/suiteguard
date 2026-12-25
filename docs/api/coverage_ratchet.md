---
title: Coverage
description: Each source file's coverage equals its committed baseline.
---

The baseline (`tests/coverage_baseline.json`) records, for each source file, the
percentage of its lines and of its branches that the tests cover, rounded down
to 0.01 %. This check measures the coverage of a pull request's own tests on its
own code and compares it with the baseline the pull request carries.

It passes only if:

- **The tests pass.** pytest exits with status 0, since the coverage of a
  failing run says nothing about the code.
- **Every source file's coverage equals its baseline entry.** A file whose
  coverage fell fails. So does one whose coverage rose without the baseline
  being raised with it: the baseline records every gain, and a later pull
  request cannot give it back unnoticed.
- **The baseline is complete.** It has an entry for every measured file, and
  none for a file that was not measured.
- **New files reach the floor.** A file the base branch's baseline does not have
  covers at least `floor` per cent of its lines and of its branches.

## Lower the baseline

Lowering an entry is a weakening of the checks. The spec check reports it as
[`coverage-lowered`](spec_check.md#coverage-lowered), so it has to be declared
in the spec-change record, in a pull request that changes no code unless
[`with-code`](spec_check.md#let-an-item-come-with-code) names the kind.

## Configure it

The settings come from the base branch's `pyproject.toml`. Both are required:

```toml
[tool.suiteguard.coverage]
baseline = "tests/coverage_baseline.json"
floor = 95.0
```

| Setting    | Meaning                                                     |
| ---------- | ----------------------------------------------------------- |
| `baseline` | the committed baseline                                      |
| `floor`    | minimum line and branch coverage of a new file, in per cent |

The tests must run with pytest-cov. Name it among the `plugins` of
[`[tool.suiteguard.base-tests]`](base_tests.md#configure-it), and pass
`--cov=<source directory>` in that table's `pytest-args` or in pytest's
`addopts`: pytest-cov measures nothing without it.

## Run it

```shell
suiteguard coverage check --work <new dir> \
    --base <base checkout> --head <checkout under test>
suiteguard coverage update [--root <checkout>]
```

`update` measures a checkout the same way and writes its baseline. It refuses to
write one from a failing run. [uv](https://docs.astral.sh/uv/) must be
installed.

The tests are the pull request's own, so a deleted test lowers the coverage it
gave. They run with the base branch's pytest settings, coverage settings and
plugins, as in [Base tests](base_tests.md). Any coverage data file the pull
request carries is removed first.

## What it does not guard against

- **Test code that tampers with its own measurement.** It runs as the same user
  as this check and could, for example, write a coverage report of its own.
- **Code that is not measured:** code moved out of the measured source
  directories, or excluded by the base branch's coverage settings
  (`exclude_also`).
- **Renamed files.** A source file renamed or moved within the measured
  directories is a new file here, held only to the floor. The spec check reports
  one whose baseline entry is lower than that of the file it replaced.
