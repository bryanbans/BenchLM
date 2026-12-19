#!/usr/bin/env python3
"""Convenience entrypoint so users can run `python vulcaris.py ...` without installing."""

from vulcaris.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
