"""Private CPU embedding worker, separate from the user's active chat model."""
import array
import http.client
import json
import math
import secrets
import socket
import subprocess
import threading
import time
from pathlib import Path

from vulcaris.airlock import AIRLOCK
from vulcaris.downloader import download_file, verify_sha256
from vulcaris.hardware import _find_llama_server, native_subprocess_env

URL = ("https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF/resolve/"
       "0188c9bf409793f810680a5a431e7b899c46104c/nomic-embed-text-v1.5.Q4_K_M.gguf")
SHA = "d4e388894e09cf3816e8b0896d81d265b55e7a9fff9ab03fe8bf4ef5e11295ac"


def normalize(values):
    # Nomic v1.5 supports truncated, renormalized Matryoshka vectors.
    mean = sum(values) / len(values)
    vector = [v - mean for v in values[:256]]
    size = math.sqrt(sum(v*v for v in vector))
    if not size or not math.isfinite(size) or len(vector) != 256:
        raise ValueError("Invalid embedding.")
    return array.array("f", (v / size for v in vector))


class Encoder:
    def __init__(self, folder):
        self.path = folder / "encoder.gguf"
        self.lock = threading.Lock()
        self.process = None
        self.last = 0
        self.closed = False

    def install(self, cancel, progress):
        if AIRLOCK.locked or AIRLOCK.ephemeral_mode:
            raise ValueError("Downloads are disabled by privacy settings.")
        download_file(URL, self.path, progress, cancel, SHA)

    def _post(self, texts):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=45)
        try:
            conn.request("POST", "/v1/embeddings", json.dumps({"input": texts, "model": "local"}),
                         {"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError("Embedding model unavailable.")
            rows = sorted(json.load(response)["data"], key=lambda row: row["index"])
            if len(rows) != len(texts):
                raise ValueError("Incomplete embeddings.")
            return [normalize(row["embedding"]) for row in rows]
        finally:
            conn.close()

    def _start(self):
        binary = _find_llama_server()
        if not binary or not verify_sha256(self.path, SHA):
            raise ValueError("Install the local engine and verified embedding model.")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.key = secrets.token_hex(32)
        self.process = subprocess.Popen(
            [binary, "-m", str(self.path), "--host", "127.0.0.1", "--port", str(self.port),
             "--api-key", self.key, "--embedding", "--pooling", "mean", "-ngl", "0",
             "-t", "4", "-tb", "4", "-c", "4096", "-b", "2048", "-ub", "2048", "-np", "1"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
            cwd=str(Path(binary).parent), env=native_subprocess_env(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(200):
            if self.process.poll() is not None:
                break
            try:
                # Do not send private input until the child is accepting authenticated requests.
                self._post(["search_query: test"])
                if self.process.poll() is None:
                    return
            except (OSError, ValueError, http.client.HTTPException):
                time.sleep(.1)
        self._stop()
        raise ValueError("Could not start embedding model.")

    def encode(self, texts, query=False):
        with self.lock:
            if self.closed or AIRLOCK.ephemeral_mode:
                raise ValueError("Embedding worker paused.")
            if self.process is None or self.process.poll() is not None:
                self._start()
            self.last = time.monotonic()
            prefix = "search_query: " if query else "search_document: "
            return self._post([prefix + text[:900] for text in texts])

    def _stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.process = None

    def release(self, closing=False):
        with self.lock:
            if closing:
                self.closed = True
            if closing or AIRLOCK.ephemeral_mode or time.monotonic() - self.last > 90:
                self._stop()
