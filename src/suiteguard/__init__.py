"""Checks that keep a pull request from quietly weakening the tests that judge it."""

from __future__ import annotations

# PEP 810: defer importlib.metadata (loaded by version.py) on 3.15+.
# Ignored on older versions, where the lazy import machinery does not exist.
__lazy_modules__ = ["suiteguard.version"]

from suiteguard.version import __version__

__all__ = ["__version__"]
