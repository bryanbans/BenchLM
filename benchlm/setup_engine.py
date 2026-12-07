"""One-command llama-server bootstrapper (`benchlm setup`) using official llama.cpp releases."""

from __future__ import annotations

import json
import platform
import shutil
import stat
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from benchlm.downloader import download_file
from benchlm.hardware import HardwareProfile, detect_hardware
from benchlm.storage import bin_dir

LLAMA_CPP_RELEASES_API = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10"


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
            if gpu_backend == "vulkan" and "vulkan" in n:
                score += 100
            elif "x64" in n:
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
    return EngineAssetChoice(
        tag=tag,
        asset_name=str(best["name"]),
        download_url=str(best["browser_download_url"]),
        size_mb=round(int(best.get("size", 0)) / (1024**2), 1),
        backend=gpu_backend,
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
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                target_name = Path(member.name).name
                if not target_name:
                    continue
                extracted = tf.extractfile(member)
                if extracted is None:
                    continue
                out_path = dest_dir / target_name
                with extracted, out_path.open("wb") as dst:
                    shutil.copyfileobj(extracted, dst)

    for exe_name in ("llama-server.exe", "llama-server"):
        candidate = dest_dir / exe_name
        if candidate.is_file():
            if platform.system() != "Windows":
                candidate.chmod(candidate.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            return candidate
    raise RuntimeError(f"Extracted {archive.name}, but llama-server executable was not found in {dest_dir}.")


def bootstrap_llama_server(
    hw: HardwareProfile | None = None,
    backend_override: str | None = None,
    dry_run: bool = False,
    target_bin_dir: Path | None = None,
) -> dict[str, Any]:
    """Resolve and optionally install the matching official llama-server binary into ~/.benchlm/bin."""
    profile = hw or detect_hardware()
    backend = backend_override if (backend_override and backend_override != "auto") else profile.gpu_backend
    release = fetch_latest_release()
    choice = select_release_asset(release, platform.system(), platform.machine(), backend)

    if dry_run:
        return {"dry_run": True, "installed": False, "asset": choice.to_dict(), "dest_dir": str(target_bin_dir or bin_dir())}

    install_dir = target_bin_dir or bin_dir()
    with tempfile.TemporaryDirectory() as td:
        archive_path = Path(td) / choice.asset_name
        download_file(choice.download_url, archive_path)
        server_exe = _extract_archive(archive_path, install_dir)

        # For Windows CUDA builds, grab the version-matched cudart zip if present in the same release
        if platform.system() == "Windows" and "cuda" in choice.asset_name.lower():
            cuda_ver = "12.4" if "12.4" in choice.asset_name else ("13.5" if "13.5" in choice.asset_name else "")
            for asset in release.get("assets") or []:
                aname = str(asset.get("name") or "")
                alow = aname.lower()
                if alow.startswith("cudart-") and "win-cuda" in alow and "x64" in alow and alow.endswith(".zip"):
                    if cuda_ver and cuda_ver not in alow:
                        continue
                    cudart_path = Path(td) / aname
                    download_file(str(asset["browser_download_url"]), cudart_path)
                    with zipfile.ZipFile(cudart_path, "r") as zf:
                        for member in zf.infolist():
                            if member.is_dir():
                                continue
                            out_path = install_dir / Path(member.filename).name
                            with zf.open(member) as src, out_path.open("wb") as dst:
                                shutil.copyfileobj(src, dst)
                    break

    # Verify executable runs
    ver_out = ""
    try:
        res = subprocess.run([str(server_exe), "--version"], capture_output=True, text=True, timeout=10, check=False)
        ver_out = (res.stdout or res.stderr or "").strip().splitlines()[0] if (res.stdout or res.stderr) else ""
    except OSError:
        pass

    return {
        "dry_run": False,
        "installed": True,
        "asset": choice.to_dict(),
        "llama_server_path": str(server_exe),
        "version_output": ver_out,
    }
