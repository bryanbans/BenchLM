"""Verify first inference through a packaged Vulcaris CLI or desktop executable."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
import shutil
import socket
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MODEL_NAME = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
MODEL_SHA256 = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
MODEL_URL = (
    "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/"
    "9217f5db79a29953eb74d5343926648285ec7e67/" + MODEL_NAME
)


def request(root: str, route: str, body: dict | None = None, timeout: int = 10) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = Request(root + route, data=data, headers={"Content-Type": "application/json", "Origin": root})
    try:
        with urlopen(req, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", errors="replace")
        raise RuntimeError(f"{route} returned HTTP {exc.code}: {detail}") from exc


def model_path(source: Path | None, home: Path) -> tuple[Path, str]:
    if source is None:
        source = home / MODEL_NAME
        req = Request(MODEL_URL, headers={"User-Agent": "Vulcaris package smoke"})
        with urlopen(req, timeout=60) as response, source.open("wb") as stream:
            shutil.copyfileobj(response, stream)
    source = source.resolve(strict=True)
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if source.name == MODEL_NAME and digest != MODEL_SHA256:
        raise RuntimeError("The test model checksum did not match.")
    return source, digest


def stop_package(process: subprocess.Popen) -> None:
    """Close the test process tree, including a Windows one-file launcher's child."""
    if process.poll() is not None:
        return
    if platform.system() == "Windows":
        # Target only this test's PID. Allow the desktop window to shut down first.
        command = [str(Path(os.environ["SystemRoot"]) / "System32" / "taskkill.exe"),
                   "/PID", str(process.pid), "/T"]
        subprocess.run(command, capture_output=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        if platform.system() == "Windows":
            subprocess.run([*command, "/F"], capture_output=True, timeout=15,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            process.kill()
        process.wait(timeout=10)


def smoke(executable: Path, gguf: Path | None, backend: str, desktop: bool) -> dict:
    with TemporaryDirectory(prefix="vulcaris-package-smoke-") as tmp:
        home = Path(tmp)
        model, digest = model_path(gguf, home)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 4141 if desktop else 0))
            port = listener.getsockname()[1]
        root = f"http://127.0.0.1:{port}"
        command = [str(executable.resolve(strict=True))]
        if not desktop:
            command += ["run", "--port", str(port), "--no-browser"]
        with (home / "process.log").open("w+b") as log:
            process = subprocess.Popen(command, env={**os.environ, "VULCARIS_HOME": tmp},
                                       stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    if process.poll() is not None:
                        raise RuntimeError(f"Vulcaris exited with status {process.returncode}")
                    try:
                        request(root, "/api/health", timeout=2)
                        break
                    except (URLError, TimeoutError):
                        time.sleep(0.5)
                else:
                    raise RuntimeError("The packaged Vulcaris server did not become reachable.")

                installed = request(root, "/api/setup", {"backend": backend}, timeout=600)
                if not installed.get("installed") or not installed.get("version_output"):
                    raise RuntimeError(f"Engine setup did not complete: {installed}")
                status = request(root, "/api/launch", {
                    "model_id": str(model), "gguf_path": str(model),
                    "context_length": 1024, "gpu_offload": backend != "cpu", "runtime_profile": "quality",
                }, timeout=60)
                for _ in range(120):
                    if status["lifecycle"] != "loading":
                        break
                    time.sleep(0.5)
                    status = request(root, "/api/status")
                if status["lifecycle"] != "ready" or status["backend_mode"] != "llama-server":
                    raise RuntimeError(f"The test model did not pass live startup: {status}")
                answer = request(root, "/v1/chat/completions", {
                    "model": status["active_model"]["id"],
                    "messages": [{"role": "user", "content": "Reply with the one word OK."}],
                    "temperature": 0, "max_tokens": 16,
                }, timeout=90)
                text = answer["choices"][0]["message"]["content"].strip()
                generated = answer.get("usage", {}).get("completion_tokens", 0)
                if not text or not generated:
                    raise RuntimeError(f"First inference did not generate text: {answer}")
                hardware = request(root, "/api/hardware")
                return {
                    "system": platform.platform(), "architecture": platform.machine(), "desktop": desktop,
                    "gpu": hardware.get("gpu_name"), "hardware_backend": hardware.get("gpu_backend"),
                    "engine_asset": installed["asset"]["asset_name"], "engine_version": installed["version_output"],
                    "model_sha256": digest, "gpu_layers": status["active_plan"]["gpu_layers"],
                    "generated_tokens": generated, "response": text,
                }
            except Exception:
                log.seek(0)
                print(log.read().decode("utf-8", errors="replace")[-4000:])
                raise
            finally:
                if process.poll() is None:
                    try:
                        request(root, "/api/stop", {}, timeout=10)
                    except (URLError, TimeoutError, RuntimeError):
                        pass
                    finally:
                        stop_package(process)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--gguf", type=Path, help="Use an existing text model instead of the pinned download.")
    parser.add_argument("--backend", choices=("auto", "cpu", "vulkan", "cuda", "rocm", "metal"), default="auto")
    parser.add_argument("--desktop", action="store_true", help="Start the packaged desktop app over port 4141.")
    args = parser.parse_args()
    print(json.dumps(smoke(args.executable, args.gguf, args.backend, args.desktop), indent=2))
