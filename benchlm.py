#!/usr/bin/env python3
"""Convenience entrypoint so users can run `python benchlm.py ...` without installing."""

from benchlm.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
