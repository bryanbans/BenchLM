"""Copy license notices from the POSIX freeze environment into the package."""

from importlib.metadata import distributions
from pathlib import Path
import shutil
import sys
import sysconfig


dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
seen = set()
for package in distributions(path=[sysconfig.get_path("purelib"), sysconfig.get_path("platlib")]):
    label = f"{package.metadata['Name']}-{package.version}"
    if label in seen:
        continue
    seen.add(label)
    for file in package.files or ():
        if not any(part.endswith(".dist-info") for part in file.parts):
            continue
        if "licenses" not in file.parts and not file.name.lower().startswith(("license", "copying", "notice")):
            continue
        source = package.locate_file(file)
        if source.is_file():
            target = dest / label / file.parent.name / file.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)

for path in (
    Path(sys.base_prefix) / "LICENSE.txt",
    Path(sysconfig.get_path("stdlib")) / "LICENSE.txt",
    Path("/usr/share/doc/python3.12/copyright"),
):
    if path.is_file():
        shutil.copyfile(path, dest / "CPython.txt")
        break
