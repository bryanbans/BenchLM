"""Standalone terminal CLI entrypoint for PyInstaller (`vulcaris-cli.exe` / `vulcaris`)."""

from __future__ import annotations

import sys

if len(sys.argv) >= 2 and sys.argv[1] == "--sandbox-worker":
    from vulcaris.sandbox import sandbox_worker_main

    raise SystemExit(sandbox_worker_main(sys.argv[2:]))

# Frozen process pools re-enter this executable for native study workers.
if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()

from vulcaris.cli import main

if __name__ == "__main__":
    from vulcaris.tempclean import sweep_in_background
    sweep_in_background()
    raise SystemExit(main())
