"""Tests for the command line and for the rule that a pull request cannot choose its checker."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from suiteguard import cli, spec_check
from suiteguard.version import __version__

ROOT = Path(__file__).parents[1]
WORKFLOW = """\
jobs:
    checks:
        uses: example/suiteguard/.github/workflows/check.yml@{commit} # v1
    other:
        steps:
            - uses: actions/checkout@{other} # v6
"""


def _checkouts(tmp_path: Path, base: str, head: str) -> list[str]:
    for name, text in (("base", base), ("head", head)):
        (tmp_path / name / "tests").mkdir(parents=True)
        (tmp_path / name / "pyproject.toml").write_text(text)
    return ["--base", str(tmp_path / "base"), "--head", str(tmp_path / "head")]


@pytest.mark.parametrize("name", list(cli.COMMANDS))
def test_each_check_is_a_subcommand(name: str, capsys: pytest.CaptureFixture[str]) -> None:
    """Every check answers ``--help`` under its own name."""
    with pytest.raises(SystemExit) as stop:
        cli.main([name, "--help"])
    assert stop.value.code == 0
    assert f"usage: suiteguard {name}" in capsys.readouterr().out


def test_a_check_runs_under_the_version_the_base_branch_names(tmp_path: Path) -> None:
    """The base branch's version is the one that counts: naming the installed one runs the check."""
    pin = f'[tool.suiteguard]\nversion = "{__version__}"\n'
    assert cli.main(["spec", *_checkouts(tmp_path, pin, pin)]) == 0


@pytest.mark.parametrize("name", list(cli.COMMANDS))
def test_another_version_than_the_base_branch_names_is_refused(
    tmp_path: Path, name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """A check does not run under a version the base branch did not choose, whatever the head names."""
    here = f'[tool.suiteguard]\nversion = "{__version__}"\n'
    arguments = _checkouts(tmp_path, '[tool.suiteguard]\nversion = "999.0"\n', here)
    arguments = [*(["check"] if name == "coverage" else []), *arguments]
    assert cli.main([name, *arguments]) == 2
    assert "version is '999.0'" in capsys.readouterr().err


def test_an_unknown_key_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A misspelt table would otherwise leave its check on the defaults without a word."""
    table = '[tool.suiteguard.specs]\nsrc = ["lib"]\n'
    assert cli.main(["spec", *_checkouts(tmp_path, table, table)]) == 2
    assert "unknown [tool.suiteguard] keys: ['specs']" in capsys.readouterr().err


@pytest.mark.parametrize("head", ['[tool.suiteguard]\nversion = "1.0"\n', ""], ids=["changed", "removed"])
@pytest.mark.parametrize("settings", ["", "[tool.suiteguard.spec]\nsettings = []\n"], ids=["default", "none-listed"])
def test_a_changed_version_of_the_checker_is_an_item(tmp_path: Path, head: str, settings: str) -> None:
    """A pull request that changes the version judging later ones must declare it, whatever ``settings`` lists."""
    base = '[tool.suiteguard]\nversion = "2.0"\n' + settings
    _checkouts(tmp_path, base, head + settings)
    config = spec_check.load_config(tomllib.loads(base))
    items = spec_check.find_items(tmp_path / "base", tmp_path / "head", config)
    assert items == ["setting-changed: pyproject.toml [tool.suiteguard.version]"]


@pytest.mark.parametrize(
    ("commit", "other", "items"),
    [
        ("b" * 40, "a" * 40, ["setting-changed: .github/workflows/checks.yml"]),
        ("a" * 40, "b" * 40, []),
    ],
    ids=["own-workflow", "another-action"],
)
def test_the_commit_of_the_checkers_workflow_is_not_an_ignored_pin(
    tmp_path: Path, commit: str, other: str, items: list[str]
) -> None:
    """Moving the workflow that runs the checks to another commit is an item; moving another action is not."""
    _checkouts(tmp_path, "", "")
    for name, text in (
        ("base", WORKFLOW.format(commit="a" * 40, other="a" * 40)),
        ("head", WORKFLOW.format(commit=commit, other=other)),
    ):
        path = tmp_path / name / ".github/workflows/checks.yml"
        path.parent.mkdir(parents=True)
        path.write_text(text)
    assert spec_check.find_items(tmp_path / "base", tmp_path / "head", spec_check.load_config({})) == items


def test_the_package_has_no_runtime_dependency() -> None:
    """The checks run before a project's environment exists, so they need the standard library only."""
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["dependencies"] == []
