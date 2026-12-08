"""One-command llama-server bootstrapper (`benchlm setup`) using official llama.cpp releases."""

from __future__ import annotations

import json
import platform
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
import threading
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from benchlm.downloader import download_file
from benchlm.hardware import HardwareProfile, detect_hardware, native_subprocess_env
from benchlm.storage import bin_dir

LLAMA_CPP_RELEASES_API = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10"
POSIX_ENGINE_TAG = "b13041"
_ENGINE_INSTALL_LOCK = threading.Lock()


@dataclass
class EngineAssetChoice:
    tag: str
    asset_name: str
    download_url: str
    size_mb: float
    backend: str
    os_name: str
    arch: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def select_release_asset(
    release_json: dict[str, Any],
    os_system: str,
    machine: str,
    gpu_backend: str,
) -> EngineAssetChoice:
    """Pick the best official llama.cpp release archive for the target OS, CPU arch, and GPU backend."""
    tag = str(release_json.get("tag_name") or "latest")
    assets = release_json.get("assets") or []
    os_low = os_system.lower()
    arch_low = machine.lower()
    is_arm = "arm" in arch_low or "aarch64" in arch_low

    def _matches(name: str) -> int:
        n = name.lower()
        if not (n.endswith(".zip") or n.endswith(".tar.gz") or n.endswith(".tgz")):
            return -1
        if "cudart" in n or "xcframework" in n or "source" in n:
            return -1
        if not n.startswith("llama-"):
            return -1

        score = 0
        if os_low == "windows":
            if "win" not in n:
                return -1
            if is_arm and "arm64" not in n:
                return -1
            if not is_arm and "x64" not in n:
                return -1
            if gpu_backend == "cuda":
                if "cuda" in n:
                    score += 100
                    if "12." in n or "cu12" in n:
                        score += 20
                elif "vulkan" in n:
                    score += 50
                elif "cpu" in n:
                    score += 10
            elif gpu_backend in ("vulkan", "rocm"):
                if "vulkan" in n:
                    score += 100
                elif "hip" in n:
                    score += 90
                elif "cpu" in n:
                    score += 10
            else:
                if "cpu" in n:
                    score += 100
                elif "vulkan" in n:
                    score += 40

        elif os_low == "darwin":
            if "macos" not in n:
                return -1
            if is_arm and "arm64" in n:
                score += 100
            elif not is_arm and "x64" in n:
                score += 100
            else:
                return -1

        elif os_low == "linux":
            if "ubuntu" not in n and "linux" not in n:
                return -1
            if is_arm and "arm64" not in n and "aarch64" not in n:
                return -1
            if not is_arm and "x64" not in n and "x86_64" not in n:
                return -1
            if gpu_backend == "cuda" and "-cuda-" in n:
                score += 120 if "-cuda-12.8-" in n else 100
            elif gpu_backend == "vulkan" and "-vulkan-" in n:
                score += 100
            elif re.search(r"-bin-(?:ubuntu|linux)-(?:x64|x86_64|arm64|aarch64)\.(?:zip|tar\.gz|tgz)$", n):
                score += 60
        else:
            return -1

        return score

    ranked: list[tuple[int, dict[str, Any]]] = []
    for asset in assets:
        name = str(asset.get("name") or "")
        sc = _matches(name)
        if sc > 0:
            ranked.append((sc, asset))

    if not ranked:
        raise RuntimeError(
            f"No matching llama.cpp release asset found for {os_system}/{machine}/{gpu_backend} in {tag}."
        )

    ranked.sort(key=lambda x: x[0], reverse=True)
    best = ranked[0][1]
    selected_name = str(best["name"]).lower()
    backend = next((kind for kind in ("cuda", "vulkan", "rocm") if f"-{kind}-" in selected_name), "cpu")
    if os_low == "darwin" and is_arm:
        backend = "metal"
    return EngineAssetChoice(
        tag=tag,
        asset_name=str(best["name"]),
        download_url=str(best["browser_download_url"]),
        size_mb=round(int(best.get("size", 0)) / (1024**2), 1),
        backend=backend,
        os_name=os_system,
        arch=machine,
    )


def fetch_latest_release() -> dict[str, Any]:
    req = urllib.request.Request(
        LLAMA_CPP_RELEASES_API,
        headers={"User-Agent": "BenchLM/0.2.0", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if isinstance(data, list):
        for rel in data:
            assets = rel.get("assets") or []
            if any(str(a.get("name", "")).lower().startswith("llama-") for a in assets):
                return rel
        if data:
            return data[0]
    return data


def _extract_archive(archive: Path, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    name_low = archive.name.lower()
    if name_low.endswith(".zip"):
        with zipfile.ZipFile(archive, "r") as zf:
            for member in zf.infolist():
                if member.is_dir():
                    continue
                target_name = Path(member.filename).name
                if not target_name:
                    continue
                out_path = dest_dir / target_name
                with zf.open(member) as src, out_path.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
    else:
        with tarfile.open(archive, "r:*") as tf:
            names = {Path(member.name).name for member in tf.getmembers() if member.isfile() or member.issym()}
            for member in tf.getmembers():
                name = Path(member.name).name
                if not name or name in (".", ".."):
                    continue
                out_path = dest_dir / name
                if member.issym():
                    # Preserve library aliases without letting links escape the staging directory.
                    target = Path(member.linkname)
                    if len(target.parts) != 1 or target.name not in names or target.name == name:
                        raise RuntimeError(f"Unsupported library alias in {archive.name}: {name}")
                    out_path.symlink_to(target.name)
                elif member.isfile():
                    extracted = tf.extractfile(member)
                    if extracted is not None:
                        with extracted, out_path.open("xb") as dst:
                            shutil.copyfileobj(extracted, dst)

    for exe_name in ("llama-server.exe", "llama-server"):
        candidate = dest_dir / exe_name
        if candidate.is_file():
            if platform.system() != "Windows":
                candidate.chmod(candidate.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            return candidate
    raise RuntimeError(f"Extracted {archive.name}, but llama-server executable was not found in {dest_dir}.")


def _posix_release() -> dict[str, Any]:
    url = LLAMA_CPP_RELEASES_API.split("?")[0] + "/tags/" + POSIX_ENGINE_TAG
    request = urllib.request.Request(url, headers={"User-Agent": "BenchLM"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def _download_asset(asset: dict[str, Any], dest: Path, require_digest: bool) -> None:
    digest = re.fullmatch(r"sha256:([a-f0-9]{64})", asset.get("digest") or "")
    if require_digest and not digest:
        raise RuntimeError(f"No SHA-256 was published for {asset['name']}.")
    download_file(asset["browser_download_url"], dest, expected_sha256=digest[1] if digest else None)


def _verify_engine(executable: Path) -> str:
    try:
        result = subprocess.run(
            [str(executable), "--version"], capture_output=True, text=True, errors="replace",
            timeout=15, env=native_subprocess_env(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"The downloaded engine could not run: {exc}") from exc
    output = "\n".join((result.stdout, result.stderr)).strip()
    if result.returncode or not output:
        detail = output.splitlines()[-1] if output else f"exit code {result.returncode}"
        raise RuntimeError(f"The downloaded engine failed its startup check: {detail}")
    version = next((line.strip() for line in output.splitlines() if "version:" in line.lower()), output.splitlines()[0])
    return version.strip()


def bootstrap_llama_server(
    hw: HardwareProfile | None = None,
    backend_override: str | None = None,
    dry_run: bool = False,
    target_bin_dir: Path | None = None,
) -> dict[str, Any]:
    """Resolve and optionally install the matching official llama-server binary into ~/.benchlm/bin."""
    profile = hw or detect_hardware()
    backend = backend_override if (backend_override and backend_override != "auto") else profile.gpu_backend
    system = platform.system()
    release = _posix_release() if system in ("Linux", "Darwin") else fetch_latest_release()
    choice = select_release_asset(release, system, platform.machine(), backend)
    install_dir = target_bin_dir or bin_dir()
    if dry_run:
        return {"dry_run": True, "installed": False, "asset": choice.to_dict(), "dest_dir": str(install_dir)}

    assets = {asset["name"]: asset for asset in release.get("assets", [])}
    install_dir.parent.mkdir(parents=True, exist_ok=True)
    with _ENGINE_INSTALL_LOCK, tempfile.TemporaryDirectory(dir=install_dir.parent) as td:
        temp = Path(td)
        staging = temp / "engine"
        archive = temp / choice.asset_name
        _download_asset(assets[choice.asset_name], archive, require_digest=system != "Windows")
        server_exe = _extract_archive(archive, staging)
        if choice.backend == "cuda":
            if system == "Linux":
                companion = assets.get("cudart-" + choice.asset_name)
                if not companion:
                    raise RuntimeError("The required CUDA runtime archive is missing from this release.")
            else:
                suffix = choice.asset_name.split("-win-cuda-", 1)[-1]
                companion = next((asset for name, asset in assets.items()
                                  if name.startswith("cudart-") and name.endswith("-win-cuda-" + suffix)), None)
            if companion:
                companion_path = temp / companion["name"]
                _download_asset(companion, companion_path, require_digest=system != "Windows")
                _extract_archive(companion_path, staging)

        version = _verify_engine(server_exe)
        (staging / "benchlm-engine.json").write_text(
            json.dumps({"backend": choice.backend, "version": version}), encoding="utf-8",
        )
        # Keep the existing installation until the complete staged engine can run.
        previous = install_dir.with_name(install_dir.name + "-previous")
        if previous.exists() and install_dir.exists():
            shutil.rmtree(previous)
        if install_dir.exists():
            install_dir.rename(previous)
        try:
            staging.rename(install_dir)
        except OSError:
            if previous.exists() and not install_dir.exists():
                previous.rename(install_dir)
            raise

    return {
        "dry_run": False,
        "installed": True,
        "asset": choice.to_dict(),
        "llama_server_path": str(install_dir / server_exe.name),
        "version_output": version,
    }
