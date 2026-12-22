"""The ``suiteguard`` command: one subcommand per check.

Each check reads its settings from its own table under ``[tool.suiteguard]`` in ``pyproject.toml``. A
subcommand refuses to run if that holds anything else, so a misspelt table cannot leave its check on
the defaults without a word. The settings are read from the checkout that sets the rules: the base
branch's, never the pull request's.
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

from suiteguard import base_tests, coverage_ratchet, spec_check
from suiteguard.version import __version__

COMMANDS = {
    "spec": (spec_check.main, "every weakening of the checks is declared, and changes no code with it"),
    "base-tests": (base_tests.main, "the base branch's tests pass against the pull request's code"),
    "coverage": (coverage_ratchet.main, "each source file's coverage equals its committed baseline"),
}


def settings_problem(root: Path) -> str | None:
    """What is wrong with the ``[tool.suiteguard]`` table of the checkout *root*, if anything."""
    path = root / "pyproject.toml"
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except tomllib.TOMLDecodeError as exc:
        return f"{path} is not valid TOML: {exc}"
    table = document.get("tool", {}).get("suiteguard", {})
    unknown = set(table) - set(COMMANDS)
    if unknown:
        return f"unknown [tool.suiteguard] keys: {sorted(unknown)}"
    return None


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(
        prog="suiteguard", description="Keep a pull request from quietly weakening the tests that judge it."
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, (_, summary) in COMMANDS.items():
        commands.add_parser(name, help=f"check that {summary}", add_help=False)
    args, rest = parser.parse_known_args(argv)

    # The checkout that sets the rules: --base, or --root for `coverage update` (here by default).
    rules = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    rules.add_argument("--base", "--root", dest="root", type=Path, default=Path())
    problem = settings_problem(rules.parse_known_args(rest)[0].root)
    if problem and not {"-h", "--help"} & set(rest):
        print(f"error: {problem}", file=sys.stderr)
        return 2
    return COMMANDS[args.command][0](rest)
