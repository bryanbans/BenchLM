"""Wrap the audited Windows ZIP in a per-user installer. No dependency changes."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import tomllib
import zipfile


def build(compiler: Path, output: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf8"))["project"]["version"]
    base = f"Vulcaris-{version}-windows-x64"
    archive = output / (base + ".zip")
    installer = output / (base + "-setup.exe")
    sums = output / "windows-SHA256SUMS.txt"
    digest = hashlib.file_digest
    with archive.open("rb") as handle:
        line = f"{digest(handle, 'sha256').hexdigest()}  {archive.name}"
    if sums.read_text(encoding="ascii").splitlines() != [line]:
        raise ValueError("Run the Windows archive audit first. Expected the exact ZIP checksum.")
    if installer.exists():
        raise FileExistsError(installer)
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(archive) as package:
            names = package.namelist()
            required = {"Vulcaris.exe", "vulcaris-cli.exe", "LICENSE", "BUNDLED-MODULES.txt", "WINDOWS-NOTICES.md"}
            if not required.issubset(names) or not any(n.startswith("licenses/") for n in names):
                raise ValueError("Incomplete Windows payload")
            package.extractall(tmp)
        subprocess.run([str(compiler), "/Q", f"/DRelease={version}", f"/DOutput={output}",
                        f"/DPayload={tmp}", str(root / "packaging/windows.iss")], check=True)
    with installer.open("rb") as handle:
        setup_hash = digest(handle, "sha256").hexdigest()
    sums.write_bytes(f"{line}\n{setup_hash}  {installer.name}\n".encode("ascii"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, help="Path to Inno Setup 6.7.3 ISCC.exe")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "dist/github")
    args = parser.parse_args()
    build(args.compiler.resolve(), args.output.resolve())
