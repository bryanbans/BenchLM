"""Assemble the audited Windows release from its build environment."""
import hashlib
import shutil
import ssl
import sys
import tomllib
from importlib.metadata import distributions
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from PyInstaller.archive.readers import CArchiveReader

root = Path(__file__).resolve().parent.parent
dist = root / "dist"
build = root / "build"
out = dist / "github"
out.mkdir(exist_ok=True)
site = Path(sys.prefix) / "Lib/site-packages"
base = Path(sys.base_prefix)
names = ("Vulcaris.exe", "vulcaris-cli.exe")
modules = set()
for name in names:
    archive = CArchiveReader(str(dist / name))
    assert not any(k.lower().startswith(("vcruntime", "api-ms-win-")) or k.lower() == "ucrtbase.dll"
                   for k in archive.toc)
    assert archive.extract("libssl-3.dll") == (base / "DLLs/libssl-3.dll").read_bytes()
    modules.update(k.split(".")[0] for k in archive.open_embedded_archive("PYZ.pyz").toc)

def notices(z, dist_info, label):
    files = [p for p in dist_info.rglob("*") if p.is_file() and (
        "licenses" in p.relative_to(dist_info).parts or
        p.name.lower().startswith(("license", "copying", "notice"))
    )]
    assert files, label
    for p in files:
        z.write(p, f"licenses/{label}/{p.relative_to(dist_info).as_posix()}")

assert ssl.OPENSSL_VERSION.startswith("OpenSSL 3.0.16 ")
version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
archive_path = out / f"Vulcaris-{version}-windows-x64.zip"
with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as z:
    for name in names:
        z.write(dist / name, name)
    z.write(root / "LICENSE", "LICENSE")
    z.write(root / "packaging/WINDOWS-NOTICES.md", "WINDOWS-NOTICES.md")
    z.write(base / "LICENSE.txt", "licenses/CPython-3.12.10/LICENSE.txt")
    z.write(build / "openssl-license.txt", "licenses/OpenSSL-3.0.16/LICENSE.txt")
    z.write(build / "proxy-license.txt", "licenses/proxy_tools-0.1.0/LICENSE.txt")
    with ZipFile(build / "webview2.nupkg") as sdk:
        hashes = {hashlib.sha256(sdk.read(n)).digest() for n in sdk.namelist() if n.endswith(".dll")}
        desktop = CArchiveReader(str(dist / "Vulcaris.exe"))
        for name in desktop.toc:
            if "Microsoft.Web.WebView2" in name or name.endswith("WebView2Loader.dll"):
                assert hashlib.sha256(desktop.extract(name)).digest() in hashes, name
        for name in ("LICENSE.txt", "NOTICE.txt"):
            z.writestr(f"licenses/WebView2-SDK-1.0.3856.49/{name}", sdk.read(name))

    packages = {"altgraph", "bottle", "cffi", "clr_loader", "packaging", "pefile", "pillow",
                "pycparser", "pyinstaller", "pyinstaller-hooks-contrib", "pypdf", "pypdfium2",
                "pythonnet", "pywebview", "pywin32-ctypes", "setuptools", "typing_extensions"}
    found = set()
    for package in distributions(path=[str(site)]):
        name = package.metadata["Name"].lower()
        if name in packages:
            found.add(name)
            notices(z, Path(package.locate_file(next(f for f in package.files
                        if f.name == "METADATA" and ".dist-info" in str(f)))).parent, f"{name}-{package.version}")
    assert found == packages
    for info in (site / "setuptools/_vendor").glob("*.dist-info"):
        notices(z, info, "setuptools-vendor/" + info.stem)
    z.writestr("BUNDLED-MODULES.txt", "\n".join(sorted(modules)) + "\n")
with ZipFile(archive_path) as z:
    assert z.testzip() is None
digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
(out / "windows-SHA256SUMS.txt").write_text(f"{digest}  {archive_path.name}\n", encoding="ascii")
print(digest, archive_path.name)
