"""Run the command line as ``python -m suiteguard``."""

from __future__ import annotations

import sys

from suiteguard.cli import main

if __name__ == "__main__":
    sys.exit(main())
