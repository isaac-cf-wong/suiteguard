---
title: Spec check
description:
    Every weakening of the checks is declared, and changes no code with it
    unless the project allows that.
---

Tests and check settings pin down behaviour. A pull request can loosen that pin:
delete a test or an assertion, skip a test, widen a tolerance, add a suppression
comment, relax a checker setting or drop a test dependency.

This check compares the base branch with the code under test and lists each such
change as an **item**, for example
`assert-removed: tests/test_grid.py::test_split`. It passes only if:

- **Every item is declared.** The pull request adds an entry for it, with the
  reason, to the spec-change record (`tests/spec_changes.toml`).
- **Every added entry is true.** It names an item the pull request contains.
- **No code changes with an item.** In a pull request with any item, the Python
  files under the source directories parse to the same syntax tree on both sides
  (comments and formatting may differ), and no other file there changes. A
  project can [exempt some items](#let-an-item-come-with-code) from this.
- **The record only gains entries.** Those already on the base branch stay as
  they are.

The check reads files only: nothing from either checkout is imported or run.

## What it reports

| Item                                          | Reported when                                                 |
| --------------------------------------------- | ------------------------------------------------------------- |
| [`test-removed`](#test-removed)               | a test is gone, renamed or moved                              |
| [`assert-removed`](#assert-removed)           | a test function has fewer assertions                          |
| [`assert-weakened`](#assert-weakened)         | a test function has fewer assertions that test equality       |
| [`raises-replaced`](#raises-replaced)         | a test file may replace `pytest.raises` or `pytest.warns`     |
| [`cases-removed`](#cases-removed)             | a parametrized test has fewer cases                           |
| [`skip-added`](#skip-added)                   | an existing test may be skipped or expected to fail           |
| [`hook-changed`](#hook-changed)               | a pytest hook is added, removed or changed                    |
| [`tolerance-loosened`](#tolerance-loosened)   | a numerical tolerance is raised or removed                    |
| [`suppression-added`](#suppression-added)     | a source file has more suppression comments, such as `# noqa` |
| [`coverage-lowered`](#coverage-lowered)       | an entry of the coverage baseline is lowered                  |
| [`checker-changed`](#checker-changed)         | one of the project's own check scripts changes                |
| [`setting-changed`](#setting-changed)         | a checker's settings or a watched file change                 |
| [`dependency-removed`](#dependency-removed)   | a dependency group or extra loses a package                   |
| [`dependency-narrowed`](#dependency-narrowed) | a package is installed in fewer environments                  |

Where the check cannot be sure, it mostly reports too much rather than too
little. What it misses is listed under "Not seen" below. If an item is reported
for a harmless change, declare it and say why it is harmless.

## Declare an item

The record is a TOML file with one `[[change]]` table per item. Name the item
exactly as the check prints it:

```toml
[[change]]
item = "assert-removed: tests/test_grid.py::test_split"
reason = "The split no longer rounds; test_split_floor pins the new rule."
```

## Let an item come with code

Some items cannot be split from the code they belong to: a `# noqa` on a new
line, or reference values that a required test compares with the code's output.
`with-code` names the ones that a pull request may declare together with code
changes:

```toml
[tool.suiteguard.spec]
files = ["tests/references/*.json"]
with-code = ["suppression-added", "tests/references/*.json"]
```

An entry is one of:

- **a kind of item**, such as `suppression-added`. It covers every item of that
  kind;
- **an entry of `files`**, written exactly as it is there. It covers the item
  `setting-changed: <file>` of each file it matches, before or after the change.
  The tables of `pyproject.toml` are items of their own
  (`setting-changed: pyproject.toml [<table>]`), which only the kind
  `setting-changed` covers, even where a file is named exactly like one.

Any other entry ends the check with an error. The items still have to be
declared, and one item that is not covered is enough to forbid code changes in
the pull request.

**What it gives up:** a covered change no longer stands in a pull request of its
own, so a defect and the change that hides it can arrive together. Only the
declaration, and whoever reviews it, is left to catch that. Name a file rather
than `setting-changed`, and leave out the kinds that decide whether a wrong
result is noticed: `test-removed`, `assert-removed`, `assert-weakened`,
`raises-replaced`, `cases-removed` and `tolerance-loosened`.

Two things are never covered, whatever `with-code` names, since they decide how
later pull requests are judged:

- the items of files in `.github/workflows`;
- the `setting-changed` items of the top-level `pyproject.toml`, in a pull
  request that changes the settings of suiteguard itself.

## Configure it

The settings come from the base branch's `pyproject.toml`, so a pull request
cannot change how it is judged. These are the defaults:

```toml
[tool.suiteguard.spec]
src = ["src"]
tests = ["tests"]
record = "tests/spec_changes.toml"
settings = [
    "tool.pytest",
    "tool.coverage",
    "tool.ruff",
    "tool.pyright",
    "tool.mypy",
]
files = [
    ".pre-commit-config.yaml",
    ".github/workflows/*.yml",
    ".github/workflows/*.yaml",
]
checkers = []
dependencies = ["dependency-groups", "project.optional-dependencies"]
with-code = []
```

| Setting        | Meaning                                                                           |
| -------------- | --------------------------------------------------------------------------------- |
| `src`          | directories of code; a pull request with items must not change them               |
| `tests`        | directories scanned for removed tests and assertions, skips, hooks and tolerances |
| `record`       | the spec-change record                                                            |
| `settings`     | checker tables of `pyproject.toml` to watch, with the files read in their place   |
| `files`        | other configuration files to watch, once the base branch has them                 |
| `checkers`     | the project's own check scripts, such as `scripts/check_units.py`                 |
| `dependencies` | tables whose groups or extras are watched for lost packages                       |
| `with-code`    | items that may [come with code](#let-an-item-come-with-code) once declared        |

## Run it

```shell
suiteguard spec --base <base checkout> --head <checkout under test>
```

A symbolic link in the checkout under test that points outside it is refused, so
a file there cannot stand in for the base branch's copy.

## The items in detail

### test-removed

`test-removed: <file>::<test>`

A test function present on the base branch is gone: deleted, renamed or moved.

Code that certainly never runs is left out of the scan, here and for the items
below. A test moved under `if False:` is therefore gone, and an assertion moved
there, or after a `return`, is removed. Left out are:

- the block of an `if` or `while` whose condition is a false constant (`False`,
  `0`, `None`, `not True`, `x and False`), and the `else` of an `if` whose
  condition is a true one;
- the block of a `for` over an empty list, tuple or dict display;
- what follows `return`, `raise`, `continue` or `break` in the same block, or an
  `if` that always ends in one.

A condition with a comparison is never taken as constant.

**Not seen:** any other way to keep a test from running or from reaching its
assertions, such as:

- a condition that happens to be false (`if 1 == 2:`, `if DISABLED:`), or an
  early `return` under one;
- an assertion in a `lambda` that is never called, or one whose failure is
  caught;
- a later definition or assignment that takes over the test's name, or
  `__test__ = False`;
- an existing test with no assertion of its own that returns early.

The base branch's copy of the test still judges that pull request in the
[base-tests check](base_tests.md). The pull requests after it are judged with
the test as merged.

### assert-removed

`assert-removed: <file>::<function>`

A function under the test directories has fewer assertions. These count:
`assert` statements, calls to functions whose name starts with `assert`, and
`pytest.raises` and `pytest.warns`.

<details markdown="1">
<summary>Assertions that hold whatever the code does do not count</summary>

Replacing an assertion with one of these is therefore an item:

- `assert True`, or another true constant.
- A tuple, list, set or dict display with an element that is not unpacked, as in
  `assert (x, "message")`. `assert [*values]` still counts.
- `not` of a false constant, and `or` with any operand of the kinds listed here.
- The same name or constant on both sides: `assert x is x`, and also `x == x`,
  which a test of NaN would be too. An attribute or subscript read twice still
  counts.
- A truth helper given such a value: `assertTrue(True)`.
- An equality helper (`assertEqual`, `assert_allclose`, `assert_frame_equal`,
  ...) given equal constants or the same name twice, by position or by keyword,
  as in `assert_allclose(a, a)`, unless `equal_nan` is anything but `True`.
  `assertIs` is judged only by identity.

Helpers are judged only as unittest's (called on `self`), numpy's or pandas' (as
imported, and not bound otherwise where the call reads the name, by Python's
scopes; a comprehension's variable counts as its function's). Other `assert*`
calls, such as a mock's `assert_called_with(1)`, always count.

</details>

<details markdown="1">
<summary>How <code>raises</code> and <code>warns</code> are recognised</summary>

- Names are followed through the file's imports, so `from pytest import raises`
  counts, and through aliases such as `catch = pytest.raises`, by Python's scope
  rules.
- A `raises` does not count if the scope the call reads it from also binds it
  another way: `raises = contextlib.nullcontext`, `def raises`, an argument, a
  relative import, `globals()["raises"] = ...`. Rebinding it to something that
  asserts nothing is thus an item.
- Replacing `pytest.raises` itself at run time does not change what is counted
  here. It is reported as [`raises-replaced`](#raises-replaced).

**Not seen:** a `raises` rebound through a star import from a module other than
pytest or unittest, through `exec` or through `builtins`. It still counts as an
assertion.

</details>

### assert-weakened

`assert-weakened: <file>::<function>`

A function under the test directories has as many assertions as before, or more,
but fewer that test equality: `assert a == b` became `assert a is not None`.
These test equality:

- an `assert` with `==`, `is`, or a call of `allclose`, `isclose`,
  `array_equal`, `array_equiv` or `equals` in its condition;
- the equality helpers of unittest, numpy and pandas (`assertEqual`, `assertIs`,
  `assert_allclose`, `assert_frame_equal`, ...);
- `pytest.raises`, `pytest.warns`, `assertRaises` and `assertWarns`, which test
  for one kind of exception or warning.

**Not seen:** any other rewriting to a weaker assertion, since only their number
is compared:

- one that still tests equality, of something that says less:
  `assert a.shape == b.shape` for `assert a == b`;
- one that did not test equality before: `assert a > 0` for `assert a > 5`;
- one made up for by an equality added to the same function;
- one in a test that loses an assertion as well, which is reported as
  [`assert-removed`](#assert-removed) only.

As above, the base branch's copy of the test still judges that pull request.

### raises-replaced

`raises-replaced: <file>`

A test file under the test directories has a place that may replace
`pytest.raises` or `pytest.warns` at run time, which reaches every test that
runs after it. It is reported when any of these is new or has changed:

- the test file itself (its code, not only its formatting or comments);
- a module under the test directories that it imports, directly or through
  others, relative imports and their packages included;
- a `conftest.py` that pytest loads for it, in its directory or any above, up to
  the repository root.

For the last two, being removed counts as well. Any of them may set what a
replacement puts in place, and when it runs.

<details markdown="1">
<summary>Which places count, and what is not seen</summary>

Places are found by their shape, whatever object they reach the helper through:

- An assignment to, or `del` of, any attribute named `raises` or `warns`:
  `pytest.raises = ...`, `pt.raises`, `sys.modules["pytest"].raises`.
- One of the strings `"pytest"`, `"raises"`, `"warns"`, `"pytest.raises"` and
  `"pytest.warns"`, written as
    - an argument of a call, by keyword or not (`setattr`,
      `monkeypatch.setattr`, `mock.patch`, `importlib.import_module`, `getattr`,
      under any name), but not as the `match=` of `raises` or `warns`;
    - a dict key: `patch.dict(sys.modules, {"pytest": ...})`;
    - the key of an assigned or deleted subscript:
      `sys.modules["pytest"] = ...`.
- One of these names as a keyword's name: `pytest.__dict__.update(raises=...)`.

This also reports code that replaces nothing, such as
`getattr(pytest, "raises")`, a keyword argument `check(raises=True)` or test
data `{"pytest": 1}`. Declare it then. A module is matched by its file name (a
package by its directory), which can only report more.

**Not seen:**

- a name built at run time (`"rai" + "ses"`), held in a variable
  (`setattr(pytest, name, ...)`) or passed by unpacking
  (`setattr(pytest, *spec)`);
- a module loaded other than by an import statement or as a `conftest.py`;
- a value read from a file that is not Python;
- a replacement made, or a value taken, outside the test directories. A module
  under the source directories is not followed, whatever `with-code` names.

</details>

### cases-removed

`cases-removed: <file>::<test>`

A `pytest.mark.parametrize` list of a test (positional or `argvalues=`) has
fewer cases.

### skip-added

`skip-added: <file>::<function>`

A function under the test directories, or the module itself (`<module>`), has
more skips: `skip`, `skipif`, `xfail` or `importorskip` from pytest or unittest,
as a marker or a call.

A mark that takes a test out of the run counts as a skip too. With
`-m "not slow"` in the base branch's pytest settings, that is `pytest.mark.slow`
on a test, its class or its module (`pytestmark`), or on a case
(`pytest.param(..., marks=...)`). The marks are the names under a `not` in the
last `-m` of `addopts` followed by the `pytest-args` of
[`[tool.suiteguard.base-tests]`](base_tests.md#configure-it). With
`-m "not (slow and gpu)"`, either mark counts, even on a test that lacks the
other and so still runs.

A skip in a **new test** is not an item, since it takes nothing away. That
covers:

- a test or test class the pull request adds to a test module. A test module is
  one pytest collects tests from by its default names: `test_*` functions and
  `Test*` classes, in `test_*.py` or `*_test.py`;
- the module level of a test module the pull request adds.

A mark in the decorators of a function the pull request adds is not an item
either, whatever the function: it reaches no other test.

Anything else the pull request adds can skip existing tests, so a skip in it
**is** an item: a fixture, helper or hook, a function nested in another, a
method added to an existing test class, and anything in a `conftest.py` or
helper module it adds, module level included.

<details markdown="1">
<summary>How skips are recognised</summary>

Skips are found under whatever name they were imported or assigned as:
`from pytest import skip as off`, `import pytest as pt`, `from pytest import *`,
`off = pytest.skip`. Names are followed without regard to scope or order, so
reusing such a name for something else can report a skip that is not one. It
cannot hide one.

**Not seen,** although it takes a test out of the run:

- a mark imported from a module of the project (`from marks import slow`);
- a mark removed, where the `-m` expression selects by it (`-m unit`);
- a mark, where `-m` is written together with another short option
  (`-xm "not slow"`).

</details>

<details markdown="1">
<summary>New tests that are taken for helpers</summary>

A skip in a new test is accepted only if pytest certainly collects that test.
These are taken for helpers, although pytest may collect them:

- a unittest `TestCase` whose name does not start with `Test`;
- a function or class with a decorator that is not certainly a `pytest.mark`
  one: a `test_*` fixture (even `autouse`), `hypothesis.given`,
  `unittest.mock.patch`, or a mark imported from another module;
- a test that the module or the class around it binds again or changes after its
  definition: `test_x = pytest.fixture(test_x)`, `TestA.__init__ = f`, a test
  defined twice or bound again by a loop;
- a class that binds `__init__`, `__new__` or a `__test__` other than `True` in
  its body (by `def` or by assignment), passes a metaclass, or has a base that
  may do any of these or that binds `__init_subclass__`. A base must be
  `object`, a unittest `TestCase` or a class of the module that passes the same
  test, so a test on an imported mixin is taken for a helper. A new class inside
  a new test class is judged too;
- every test of a module with a star import from anything but pytest or
  unittest;
- every test of a module that does something on import that is not known to be
  harmless, such as building an object of another package
  (`SERIES = TimeSeries(...)`). Build it in a fixture or in the test, or declare
  the item.

</details>

<details markdown="1">
<summary>What a test module may do on import</summary>

Other code can find pytest or the module by itself and change it, however it is
called
(`operator.methodcaller("__setat" + "tr__", name, f)(pkgutil.resolve_name(__name__))`),
so only what is known to be harmless is allowed.

**Code run on import** is the module's top level, class bodies, decorators,
defaults and annotations, and every function or class of the module whose name
that code reads (`helper()`, `Helper().go()`), and so on. The body of
`if __name__ == "__main__":` is not part of it.

It may:

- call functions of the module, its classes whose bases are harmless too, marks,
  exceptions, and the functions and methods listed in the source as `_HARMLESS`,
  `_HARMLESS_MODULES` and `_HARMLESS_METHODS`: most built-ins that change
  nothing, `Path`, `re.compile`, `math`, NumPy's constructors;
- decorate with marks, functions of the module, and those listed as
  `_HARMLESS_DECORATORS`.

It may not:

- use `with`, an augmented assignment, or a class keyword other than a plain
  `metaclass`;
- store or delete an attribute or an item;
- bind a special method other than by `def`;
- give a mark one argument alone that is not a written constant, since
  `pytest.mark.slow(f)` is `f`.

**A name is judged by what the module binds it to at its top level**: an import,
an assignment such as `needs = pytest.mark.skipif(...)`, or a class. A name
bound more than once is judged by every binding, and so is one that code run on
import declares `global`.

**Not seen:** what other modules, plugins or `conftest.py` files do when they
are only imported or used as a base, an attribute or an operand. An existing
helper that gives the test module an autouse fixture when it is imported is one.
A skip in a helper the pull request adds or changes is itself an item.

</details>

### hook-changed

`hook-changed: <file>::<function>`

A pytest hook under the test directories was added, removed or changed, compared
by syntax tree. A hook is a function or method named `pytest_*`, or marked with
`hookimpl`. It can deselect, skip or mark existing tests, or rewrite their
outcome, without calling a skip. One already reported as `skip-added` is not
reported again.

**Not seen:** hooks loaded from outside the test directories, such as a plugin
named in `pytest_plugins` or loaded by an installed package.

### tolerance-loosened

`tolerance-loosened: <file>::<function> <name>`

A tolerance in a test function was raised, removed (falling back to the default)
or changed to something that is not a number. A tolerance is an `atol`, `rtol`,
`abs` or `rel` argument, or a name such as `ATOL` or `POSITION_TOLERANCE`
assigned a number.

Lowering one is not an item, and one that disappears with a removed assertion is
part of that `assert-removed` item.

<details markdown="1">
<summary>Which calls are compared with each other</summary>

Each tolerance is compared with the value passed to the same call on the base
branch. Changed calls are then paired across the two sides, most similar text
first and each call at most once; a tie goes to the call that comes first. So an
edited call is not always paired with its own former version.

An edited call paired with a removed one is compared with the removed call's
tolerance. Raising its own up to that value is then covered by the
`assert-removed` item and not reported separately. For example, on the base
branch:

```python
def test_mass_and_spin(model, x, mass, spin):
    assert_allclose(model.mass(x), mass, rtol=1e-2)
    assert_allclose(remnant_spin(x), spin, rtol=1e-8)
```

In the pull request:

```python
def test_mass_and_spin(model, x, mass, spin):
    assert_allclose(model.mass(x)[1], spin, rtol=1e-2)
```

The spin comparison went from `rtol=1e-8` to `1e-2`, but its new form resembles
the removed mass comparison more than its own former version. It is paired with
that one, which already had `1e-2`, and only `assert-removed` is reported. At
`rtol=1e-1` it would be reported as `tolerance-loosened` too. The reason given
for the removed assertion should then mention the tolerance.

</details>

<details markdown="1">
<summary>A call that gains a tolerance</summary>

A call that passed no tolerance and gains one is compared with the default it
fell back to. The call may be kept, or edited and paired as above: with calls to
the same function first, then with calls to any of the functions in this table.

| Function                          | Arguments      |
| --------------------------------- | -------------- |
| numpy's `allclose` and `isclose`  | `rtol`, `atol` |
| numpy's `testing.assert_allclose` | `rtol`, `atol` |
| `pytest.approx`                   | `rel`, `abs`   |

For any other function the default is not known, so any value it gains is an
item.

</details>

<details markdown="1">
<summary>Tolerances passed as <code>**mapping</code></summary>

`**mapping` arguments may pass any tolerance. Adding, changing or replacing them
is an item, and so is dropping them from one of the functions in the table
above.

A mapping (`{...}`, a dict comprehension or `dict(...)`) that may reach a call
as `**mapping` is followed like a call to a function whose default is not known:
a tolerance key it gains, raises or drops is an item, and so is a key it
computes. It may reach a call when it is

- written there;
- bound to a name the same function passes as `**name`;
- bound at module level to a name that the module passes so, or that a test file
  imports from it, by name or `*`, and passes so;
- returned by a function, lambda or fixture that any test file passes as
  `**name` or `**name()`, or imports under another name and passes so.

Mappings bound to different names are compared separately. The keys of other
mappings are data and are not followed, though a tolerance keyword passed to
`dict(...)` is compared like any call's.

An import is matched to a module by its file name, so two modules of the same
name in different directories are not told apart. That can only report a mapping
that is not passed, never hide one.

</details>

**Not seen:** a tolerance passed by position, a mapping bound to an attribute or
by unpacking, and a mapping changed in place (`opts["rtol"] = ...`,
`opts.update(...)`).

### suppression-added

`suppression-added: <file>`

A file under the source directories (`src`) has more suppression comments of any
one kind and rule code. Test files are not read for these. The comments are
`# type: ignore`, `# pyright: ignore`, `# noqa`, or `# pragma: no cover` /
`no branch`.

- One removed does not pay for another added.
- A code added to an existing comment is an item: `# noqa: E501` to
  `# noqa: E501,F401`.
- A comment that names no code is an item too, since it suppresses every rule.
  Narrowing such a comment to named codes is therefore also reported.
- A `# pyright:` comment sets options for its whole file. The `basic` and
  `standard` modes count, and so does a rule set to anything but `true` or
  `error`, such as `# pyright: reportReturnType=false`. `# pyright: strict` does
  not.

**Not seen:** a `# pyright: strict` comment that is removed, and mypy's
`# mypy:` comments.

### coverage-lowered

`coverage-lowered: <file>`

An entry of the coverage baseline named by `[tool.suiteguard.coverage]` (see
[Coverage](coverage_ratchet.md)) was lowered, or removed while its source file
remains. A value that is not a finite number counts as lowered unless it is
unchanged.

`coverage-lowered: <old file> -> <new file>`

A source file was renamed or moved, and the new file's baseline entry is lower
than the old file's. The coverage check holds a file that the base branch's
baseline does not have only to the floor, so a rename would otherwise lower it
unnoticed.

<details markdown="1">
<summary>What counts as a rename</summary>

- A removed file and an added one count as a rename when at least half the
  distinct non-blank lines of the one with more of them appear in the other, in
  any order (git's rename threshold). A line repeated in both, such as `pass`,
  counts once.
- Each file is paired at most once, most similar first.
- Only files inside the checkouts are read.

**Not seen:** a file split into several, none of them half the old one, or
merged into one more than twice its size.

</details>

### checker-changed

`checker-changed: <file>`

A check script of the project's own, named by `checkers`, or a module beside it
that it imports, changed or was removed. Imports are followed in turn, with the
packages the modules are in; a package shadows a module of the same name.

Python files are compared by syntax tree, so comments and formatting do not
count. A script the base branch does not have yet can be added.

**Not seen:** modules loaded by anything but an `import` statement, such as
`importlib` or `exec`.

### setting-changed

`setting-changed: pyproject.toml [<table>]`

A checker table present on the base branch (pytest, coverage, ruff, ...) changed
or was removed. The settings of suiteguard itself are always watched, whatever
`settings` lists.

`setting-changed: <file>`

A watched configuration file, such as the pre-commit configuration or a
workflow, changed or was removed. A file that a checker named in `settings`
reads in place of its table counts when it is added, too:

| Checker  | Files                                                    |
| -------- | -------------------------------------------------------- |
| pytest   | `pytest.toml`, `pytest.ini`, and both with a leading dot |
| coverage | `.coveragerc`, `.coveragerc.toml`                        |
| ruff     | `ruff.toml`, `.ruff.toml`                                |
| pyright  | `pyrightconfig.json`                                     |
| mypy     | `mypy.ini`, `.mypy.ini`                                  |

- Any change to such a file is an item, one of its comments included.
- A `setup.cfg` with a section for pytest, coverage or mypy, before or after the
  change, is treated the same, and so is a `tox.ini` with one for pytest or
  coverage.
- The case of a file's name does not matter: `Ruff.toml` counts as well, since
  Windows and macOS by default open it for `ruff.toml`. A letter whose upper or
  lower case is a plain one, such as the dotless `ı`, counts as that one.
- The files count in every directory, `dist` and `node_modules` included, and so
  does a checker's table in a `pyproject.toml` below the top. Which of them a
  checker uses depends on where it is started and what it is given, so a file
  that no run uses, such as one among test data, is an item too.
- A linked directory is searched as well, and its files count at the link's path
  too. A link to a directory outside the checkout ends the check with an error,
  unless only the base branch has it.
- In a git checkout, files that git ignores and does not track, such as a local
  `.venv`, are left out. A committed file always counts, whatever `.gitignore`
  says.
- A configuration file or a directory that cannot be read ends the check with an
  error.

**Not seen:** a file named by a command-line option or an environment variable,
or by a setting such as ruff's `extend`, unless `files` lists it, and the files
of a git submodule, which the action does not check out: a submodule moved to
another commit is not an item.

Version pins are ignored (`rev:` lines, the commit an action is pinned to),
except the commit that suiteguard's own action is pinned to. That commit is the
version that judges pull requests: a pull request is judged by the one the base
branch names, and the item keeps a change of it from altering the checks of
later pull requests unannounced. A workflow that uses the action is therefore
always watched, whatever `files` lists.

### dependency-removed

`dependency-removed: <group> <package>`

A dependency group or optional extra lost a package, which can make the tests
that need it skip.

### dependency-narrowed

`dependency-narrowed: <group> <package>`

A package of a dependency group or optional extra may be installed in fewer
environments: none of its entries is unmarked, and the environment markers
(`; python_version < '3.13'`) of its entries on the base branch are not all
kept.

Removing a marker, or adding an entry, is not an item. Markers are compared as
written inside their quoted values, ignoring spacing and quotes outside them.
