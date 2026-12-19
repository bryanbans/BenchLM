"""Remove Vulcaris's own leftover PyInstaller extraction folders from %TEMP%.

A one-file executable unpacks into %TEMP%\\_MEI<id> and deletes it on a normal exit. A forced exit
(Task Manager, a crash, shutting down Windows) leaves the folder behind, about 35 MB each time.
"""

from __future__ import annotations

import shutil
import sys
import threading
import time
from pathlib import Path

STALE_SUFFIX = ".vulcaris-stale"
LEGACY_STALE_SUFFIX = ".benchlm-stale"
MIN_AGE_S = 600


def _is_ours(folder: Path) -> bool:
    if any((folder / name / "manifest.json").is_file() for name in ("vulcaris", "benchlm")):
        return True
    # An interrupted cleanup can leave Vulcaris's empty folder tree behind.
    return any((folder / name).is_dir() for name in ("vulcaris", "benchlm")) and not any(
        f.is_file() for f in folder.rglob("*"))


def sweep(root: Path, current: Path | None = None, *, min_age_s: float = MIN_AGE_S,
          now: float | None = None) -> dict[str, int]:
    """Delete stale Vulcaris extraction folders under `root`. Returns counts and bytes removed."""
    now = time.time() if now is None else now
    removed = skipped = freed = 0
    current = current.resolve() if current else None
    for folder in sorted(root.glob("_MEI*")):
        try:
            if not folder.is_dir() or folder.is_symlink():
                continue
            if folder.name.endswith((STALE_SUFFIX, LEGACY_STALE_SUFFIX)):
                target = folder
            else:
                if (current and folder.resolve() == current) or not _is_ours(folder):
                    continue
                if now - folder.stat().st_mtime < min_age_s:
                    skipped += 1
                    continue
                target = folder.with_name(folder.name + STALE_SUFFIX)
                # A running copy keeps DLLs loaded from its folder, so Windows refuses the rename.
                folder.rename(target)
            size = sum(f.stat().st_size for f in target.rglob("*") if f.is_file())
            shutil.rmtree(target, ignore_errors=True)
            if not target.exists():
                removed += 1
                freed += size
        except OSError:
            skipped += 1
    return {"removed": removed, "skipped": skipped, "bytes_freed": freed}


def sweep_in_background() -> threading.Thread | None:
    """Start a sweep for packaged builds only. Source checkouts have no extraction folder."""
    base = getattr(sys, "_MEIPASS", None)
    if not getattr(sys, "frozen", False) or not base:
        return None
    current = Path(base)
    thread = threading.Thread(target=sweep, args=(current.parent, current), daemon=True, name="vulcaris-tempclean")
    thread.start()
    return thread
