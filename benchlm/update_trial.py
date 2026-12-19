"""First start after an automatic update.

The installer checks the new desktop with an empty profile before switching
versions. This covers what that check cannot: the first starts with the
user's own data. Until the window has loaded once, a crash or a startup error
offers to open the previous version, which setup keeps beside the new one.
"""
import ctypes
import os
from pathlib import Path
import re
import subprocess
import sys

from benchlm import __version__
from benchlm.storage import benchlm_home
from benchlm.updates import installed

RECORD = "last-update.txt"
TRIAL = "update-trial.txt"


def _version(text):
    if re.fullmatch(r"(?:0|[1-9]\d{0,5})(?:\.(?:0|[1-9]\d{0,5})){2}", text, re.ASCII):
        return tuple(map(int, text.split(".")))


def pending(home):
    """True while this version was installed by the updater and has not yet loaded its window."""
    try:
        tag = (home / RECORD).read_text("ascii").split()[0]
    except (OSError, IndexError, UnicodeError):
        return False
    return tag == f"v{__version__}"


def previous_build():
    """The newest earlier version kept in the install's versions folder."""
    current = _version(__version__)
    folder = Path(sys.executable).parent.parent
    found = []
    try:
        for entry in folder.iterdir():
            number = _version(entry.name)
            if number and number < current and (entry / "BenchLM.exe").is_file():
                found.append((number, entry))
    except OSError:
        return None
    return max(found)[1] if found else None


def ask(previous):
    text = (f"BenchLM {__version__} did not finish starting after the update.\n\n"
            f"Open the previous version ({previous}) instead? Your chats, models and settings stay in place.\n\n"
            f"Choose No to try {__version__} again.")
    # MB_YESNO | MB_ICONWARNING | MB_SETFOREGROUND; IDYES is 6.
    return ctypes.windll.user32.MessageBoxW(None, text, "BenchLM", 0x4 | 0x30 | 0x10000) == 6


def offer(home):
    """Ask to open the previous version. True when it was started and this process should exit."""
    previous = previous_build()
    if previous is None or not ask(previous.name):
        return False
    subprocess.Popen([str(previous / "BenchLM.exe")], cwd=previous,
                     env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
    return True


def begin():
    """Call first at startup. False means the previous version was opened instead."""
    if not installed():
        return True
    home = benchlm_home()
    if not pending(home):
        return True
    trial = home / TRIAL
    if trial.is_file() and offer(home):
        return False
    trial.write_text("1", encoding="ascii")
    return True


def failed():
    """Call when startup raised. True when the previous version was opened."""
    try:
        if installed() and pending(benchlm_home()):
            return offer(benchlm_home())
    except (OSError, ValueError):
        pass
    return False


def confirm():
    """The window loaded: the update is complete."""
    if not installed():
        return
    home = benchlm_home()
    if pending(home):
        (home / RECORD).unlink(missing_ok=True)
    (home / TRIAL).unlink(missing_ok=True)
