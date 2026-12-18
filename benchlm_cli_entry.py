"""Standalone terminal CLI entrypoint for PyInstaller (`benchlm-cli.exe` / `benchlm`)."""

from __future__ import annotations

import sys

if len(sys.argv) >= 2 and sys.argv[1] == "--sandbox-worker":
    from benchlm.sandbox import sandbox_worker_main

    raise SystemExit(sandbox_worker_main(sys.argv[2:]))

# Frozen process pools re-enter this executable for native study workers.
if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()

from benchlm.cli import main

if __name__ == "__main__":
    from benchlm.tempclean import sweep_in_background
    sweep_in_background()
    raise SystemExit(main())
