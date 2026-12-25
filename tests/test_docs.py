"""The reference pages under docs/api say what the checks do."""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

from suiteguard import base_tests, coverage_ratchet, spec_check

_PAGES = Path(__file__).parents[1] / "docs/api"


def _page(name: str) -> str:
    return (_PAGES / f"{name}.md").read_text(encoding="utf-8")


def _configuration(name: str) -> dict:
    """The table shown under "Configure it", as the pyproject.toml it stands for."""
    section = _page(name).split("\n## Configure it\n")[1].split("\n## ")[0]
    (block,) = re.findall(r"^```toml\n(.*?)^```$", section, flags=re.MULTILINE | re.DOTALL)
    return tomllib.loads(block)


def _documented_settings(name: str) -> set[str]:
    """The settings the table under "Configure it" describes."""
    section = _page(name).split("\n## Configure it\n")[1].split("\n## ")[0]
    return set(re.findall(r"^\| `([a-z-]+)` ", section, flags=re.MULTILINE))


def _written_items() -> list[ast.expr]:
    """What the spec check puts in its sets of items: ``items.add(...)`` and f-strings in a set display."""
    found: list[ast.expr] = []
    for node in ast.walk(ast.parse(Path(spec_check.__file__).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "items.add":
            found += node.args
        elif isinstance(node, ast.Set | ast.SetComp):
            elements = node.elts if isinstance(node, ast.Set) else [node.elt]
            found += [element for element in elements if isinstance(element, ast.JoinedStr)]
    return found


def _written_kind(item: ast.expr) -> str | None:
    """The kind an item is written with, or None if it does not start with one as literal text."""
    start = item.values[0] if isinstance(item, ast.JoinedStr) else item
    match = re.match(r"([a-z]+(?:-[a-z]+)*): ", str(start.value)) if isinstance(start, ast.Constant) else None
    return match[1] if match else None


def test_the_spec_check_page_shows_the_default_configuration() -> None:
    """The configuration shown is the one the check falls back to, and each setting is described."""
    shown = _configuration("spec_check")
    assert shown["tool"]["suiteguard"]["spec"] == spec_check.DEFAULT_CONFIG
    assert _documented_settings("spec_check") == set(spec_check.DEFAULT_CONFIG)
    assert spec_check.load_config(shown)["record"] == "tests/spec_changes.toml"


def test_the_base_tests_page_shows_a_configuration_the_check_accepts() -> None:
    """The configuration shown names every setting and loads, and the defaults given are the check's."""
    shown = _configuration("base_tests")
    assert set(shown["tool"]["suiteguard"]["base-tests"]) == set(base_tests.DEFAULT_CONFIG)
    assert base_tests.load_config(shown) == shown["tool"]["suiteguard"]["base-tests"]
    rows = re.findall(r"^\| `([a-z-]+)` +\| `(\[.*?\])` ", _page("base_tests"), flags=re.MULTILINE)
    assert {name: ast.literal_eval(default) for name, default in rows} == base_tests.DEFAULT_CONFIG


def test_the_coverage_page_shows_a_configuration_the_check_accepts() -> None:
    """The configuration shown loads, which takes every setting, and each setting is described."""
    shown = _configuration("coverage_ratchet")
    assert coverage_ratchet.load_config(shown) == shown["tool"]["suiteguard"]["coverage"]
    assert _documented_settings("coverage_ratchet") == set(shown["tool"]["suiteguard"]["coverage"])


def test_every_kind_of_item_has_its_section_and_its_row() -> None:
    """The kinds with a section, those in the overview table and those the check reports are the same."""
    page = _page("spec_check")
    sections = re.findall(r"^### ([a-z-]+)$\n\n`([a-z-]+): ", page, flags=re.MULTILINE)
    rows = re.findall(r"^\| \[`([a-z-]+)`\]\(#([a-z-]+)\) ", page, flags=re.MULTILINE)
    assert [title for title, _ in sections] == [form for _, form in sections]
    assert [name for name, _ in rows] == [target for _, target in rows] == [title for title, _ in sections]
    assert {name for name, _ in rows} == {_written_kind(item) for item in _written_items()} == spec_check.KINDS


def test_every_item_is_written_with_its_kind() -> None:
    """The check writes the kind of each item out where it adds it, so the test above sees every kind.

    ``tests/conftest.py`` also looks up the kind of each item the tests produce, however it was built.
    """
    assert [ast.unparse(item) for item in _written_items() if _written_kind(item) is None] == []
