#!/usr/bin/env python3
"""Run directly from a checkout without installing a package."""
import sys

sys.dont_write_bytecode = True

from harnesskit.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
