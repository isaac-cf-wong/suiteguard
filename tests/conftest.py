"""Fixtures that apply to every test."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from suiteguard import spec_check

_PAGE = Path(__file__).parents[1] / "docs/api/spec_check.md"


@pytest.fixture(autouse=True)
def _every_reported_kind_has_its_section(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail a test in which the spec check reports a kind of item its reference page does not describe."""
    described = set(re.findall(r"^### ([a-z-]+)$", _PAGE.read_text(encoding="utf-8"), flags=re.MULTILINE))
    find_items = spec_check.find_items

    def checked(base: Path, head: Path, config: dict) -> list[str]:
        items = find_items(base, head, config)
        unknown = {item.partition(":")[0] for item in items} - described
        assert not unknown, f"docs/api/spec_check.md has no section for {sorted(unknown)}"
        return items

    monkeypatch.setattr(spec_check, "find_items", checked)
