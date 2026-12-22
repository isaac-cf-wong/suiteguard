"""Tests for the command line and for the rule that a pull request cannot choose its checker."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from suiteguard import cli, spec_check

ROOT = Path(__file__).parents[1]
WORKFLOW = """\
jobs:
    checks:
        steps:
            - uses: actions/checkout@{other} # v6
            - uses: example/suiteguard@{commit} # v1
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


@pytest.mark.parametrize("name", list(cli.COMMANDS))
def test_a_version_in_the_settings_is_refused(tmp_path: Path, name: str, capsys: pytest.CaptureFixture[str]) -> None:
    """The version that judges is the one that runs: naming one in the settings has no effect, and says so."""
    arguments = _checkouts(tmp_path, '[tool.suiteguard]\nversion = "1.0"\n', "")
    arguments = [*(["check"] if name == "coverage" else []), *arguments]
    assert cli.main([name, *arguments]) == 2
    assert "unknown [tool.suiteguard] keys: ['version']" in capsys.readouterr().err


def test_an_unknown_key_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A misspelt table would otherwise leave its check on the defaults without a word."""
    table = '[tool.suiteguard.specs]\nsrc = ["lib"]\n'
    assert cli.main(["spec", *_checkouts(tmp_path, table, table)]) == 2
    assert "unknown [tool.suiteguard] keys: ['specs']" in capsys.readouterr().err


@pytest.mark.parametrize("head", ["[tool.suiteguard.coverage]\nfloor = 1.0\n", ""], ids=["changed", "removed"])
@pytest.mark.parametrize("settings", ["", "[tool.suiteguard.spec]\nsettings = []\n"], ids=["default", "none-listed"])
def test_a_changed_setting_of_the_checker_is_an_item(tmp_path: Path, head: str, settings: str) -> None:
    """A pull request that changes how later ones are judged must declare it, whatever ``settings`` lists."""
    base = "[tool.suiteguard.coverage]\nfloor = 95.0\n" + settings
    _checkouts(tmp_path, base, head + settings)
    config = spec_check.load_config(tomllib.loads(base))
    items = spec_check.find_items(tmp_path / "base", tmp_path / "head", config)
    assert items == ["setting-changed: pyproject.toml [tool.suiteguard.coverage]"]


@pytest.mark.parametrize("settings", ["", "[tool.suiteguard.spec]\nfiles = []\n"], ids=["default", "none-listed"])
@pytest.mark.parametrize(
    ("commit", "other", "items"),
    [
        ("b" * 40, "a" * 40, ["setting-changed: .github/workflows/checks.yml"]),
        ("a" * 40, "b" * 40, []),
    ],
    ids=["own-action", "another-action"],
)
def test_the_commit_of_the_checkers_action_is_not_an_ignored_pin(
    tmp_path: Path, commit: str, other: str, items: list[str], settings: str
) -> None:
    """Moving the action that runs the checks is an item, whatever ``files`` lists; moving another one is not."""
    _checkouts(tmp_path, settings, settings)
    config = spec_check.load_config(tomllib.loads(settings))
    for name, text in (
        ("base", WORKFLOW.format(commit="a" * 40, other="a" * 40)),
        ("head", WORKFLOW.format(commit=commit, other=other)),
    ):
        path = tmp_path / name / ".github/workflows/checks.yml"
        path.parent.mkdir(parents=True)
        path.write_text(text)
    assert spec_check.find_items(tmp_path / "base", tmp_path / "head", config) == items


def test_a_workflow_linked_outside_the_checkout_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A workflow is read even when ``files`` does not list it, so it cannot be a link to the base branch's copy."""
    settings = "[tool.suiteguard.spec]\nfiles = []\n"
    arguments = _checkouts(tmp_path, settings, settings)
    base, head = (tmp_path / name / ".github/workflows/checks.yml" for name in ("base", "head"))
    base.parent.mkdir(parents=True)
    head.parent.mkdir(parents=True)
    base.write_text(WORKFLOW.format(commit="a" * 40, other="a" * 40))
    head.symlink_to(base)
    assert cli.main(["spec", *arguments]) == 2
    assert "checks.yml is a link to outside the checkout" in capsys.readouterr().err


def test_the_package_has_no_runtime_dependency() -> None:
    """The checks run before a project's environment exists, so they need the standard library only."""
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["dependencies"] == []
