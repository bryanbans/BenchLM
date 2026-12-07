"""Require the system-installed Microsoft VC runtime for Windows redistribution."""
import sys
from pathlib import Path

spec = Path(sys.argv[1])
source = spec.read_text(encoding="utf-8")
marker = "pyz = PYZ(a.pure)"
assert source.count(marker) == 1
spec.write_text(source.replace(marker, """a.binaries = [
    item for item in a.binaries
    if not item[0].lower().startswith(("vcruntime", "api-ms-win-"))
    and item[0].lower() != "ucrtbase.dll"
]
""" + marker), encoding="utf-8")
