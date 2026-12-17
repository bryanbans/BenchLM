"""User-initiated public Hub lookups. No account, remote code or arbitrary URLs."""
from collections import OrderedDict
from dataclasses import dataclass
import json
import math
import re
import shutil
import threading
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, Request

from benchlm.airlock import AIRLOCK
from benchlm.models import ModelSpec

REPO = re.compile(r"[A-Za-z0-9][\w.-]{0,63}/[A-Za-z0-9][\w.-]{0,95}", re.ASCII)
FILE = re.compile(r"[a-z0-9][a-z0-9_.-]{0,108}[.-](Q[34568]_[0K](?:_[SML])?)\.gguf", re.I)
MAX_BODY = 2_000_000


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _read(path):
    if AIRLOCK.locked:
        raise ValueError("Offline Lock is on. Local recommendations still work.")
    req = Request("https://huggingface.co/api/models" + path, headers={"Accept": "application/json"})
    with build_opener(_NoRedirect).open(req, timeout=10) as response:
        data = response.read(MAX_BODY + 1)
    if len(data) > MAX_BODY:
        raise ValueError("Too many files to review. Try a smaller repository.")
    return json.loads(data)


def _public(item):
    return (isinstance(item, dict) and isinstance(item.get("id"), str)
            and REPO.fullmatch(item["id"]) and ".." not in item["id"]
            and not any(item.get(k) for k in ("private", "gated", "disabled")))


def search(query):
    if not isinstance(query, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _./+-]{1,95}", query):
        raise ValueError("Enter 2–96 characters from a model name.")
    rows = _read("?" + urlencode(dict(search=query, filter="gguf", sort="downloads", limit=12)))
    if not isinstance(rows, list):
        raise ValueError("Unexpected search response.")
    return [r["id"] for r in rows if _public(r)]


@dataclass(frozen=True)
class HubModel(ModelSpec):
    revision: str = ""
    remote_file: str = ""
    file_bytes: int = 0

    @property
    def url(self):
        return f"https://huggingface.co/{self.hf_repo}/resolve/{self.revision}/{self.remote_file}"


class Discovery:
    """Only reviewed immutable artifacts can enter the download queue."""
    def __init__(self):
        self._files = OrderedDict()
        self._lock = threading.Lock()

    def selected(self, key):
        with self._lock:
            if not isinstance(key, str) or key not in self._files:
                raise ValueError("Review the repository again before downloading.")
            return self._files[key]

    def review(self, repo, hardware, directory, reserve=0, gpu=True):
        if not isinstance(repo, str) or not REPO.fullmatch(repo) or ".." in repo:
            raise ValueError("Select a public repository from the results.")
        if type(reserve) not in (float, int) or not math.isfinite(reserve) or not 0 <= reserve <= 1024:
            raise ValueError("Check the memory reserve.")
        data = _read("/" + repo + "?blobs=true")
        if not _public(data) or data["id"] != repo or not isinstance(data.get("sha"), str) or not re.fullmatch("[a-f0-9]{40}", data["sha"]):
            raise ValueError("Public revision unavailable.")
        revision = data["sha"]
        card = data.get("cardData") or {}
        license_name = card.get("license") if isinstance(card, dict) else None
        info = data.get("gguf") or {}
        siblings = data.get("siblings")
        if not isinstance(siblings, list) or not isinstance(info, dict):
            raise ValueError("No readable GGUF metadata.")
        arch = info.get("architecture")
        if (arch not in ("qwen2", "qwen3", "llama", "gemma2", "phi3", "mistral", "smollm3")
                or re.search(r"vision|[-_.]vl[-_.]|embed|rerank|llava", repo, re.I)
                or any("mmproj" in str(s.get("rfilename")).lower() for s in siblings if isinstance(s, dict))):
            raise ValueError("Choose a supported text GGUF. For images, use the curated vision catalog.")
        disk = shutil.disk_usage(directory).free / 2**30
        ram = max(0, hardware.ram_available_gb - 2)
        vram = max([0] + [g.vram_free_gb for g in hardware.gpus if gpu and not g.shared_memory])
        vram = max(0, vram - reserve - 1)
        results = []
        seen = set()
        # Publishers may offer the same bytes under several quantization labels.
        for row in sorted(siblings, key=lambda r: not (isinstance(r, dict) and
                          str(r.get("rfilename")).upper().endswith("Q4_K_M.GGUF"))):
            if not isinstance(row, dict):
                continue
            name, size, lfs = row.get("rfilename"), row.get("size"), row.get("lfs")
            match = isinstance(name, str) and name.isascii() and FILE.fullmatch(name)
            if not match or ".." in name or re.search(r"mmproj|adapter|-\d{5}-of-|imatrix", name, re.I):
                continue
            if type(size) is not int or not 16*2**20 <= size <= 256*2**30 or not isinstance(lfs, dict):
                continue
            digest = lfs.get("sha256")
            if lfs.get("size") != size or not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
                continue
            if digest in seen:
                continue
            seen.add(digest)
            gb = size / 2**30
            quant = match.group(1).upper()
            dest = "hf-" + digest[:16] + "-" + name
            key = "hub:" + revision + ":" + digest
            model = HubModel(key, name, arch, "unknown", quant, gb, 0, 0, ("chat",),
                             "Community GGUF", repo, dest, sha256=digest, revision=revision,
                             remote_file=name, file_bytes=size, source="hub")
            # A screening estimate only. Final layer and KV planning needs the downloaded header.
            fits = gb + 1.5 <= ram + vram
            tier = "GPU" if gb + 1.5 <= vram else ("GPU + RAM" if vram else "RAM")
            reason = ("Already on disk" if (directory / dest).exists() else
                      "Low disk space" if disk < gb + 1.5 else "Tight memory" if not fits else "")
            if not reason:
                with self._lock:
                    self._files[key] = model
                    if len(self._files) > 256:
                        self._files.popitem(last=False)
            results.append(dict(id=key, name=name, quant=quant, size=round(gb, 2), sha256=digest,
                                tier=tier, reason=reason, available=not reason))
        results.sort(key=lambda x: (not x["available"], x["tier"] != "GPU",
                                   x["quant"] != "Q4_K_M", abs(int(x["quant"][1])-4), x["size"]))
        return dict(repo=repo, revision=revision, architecture=arch, files=results[:12],
                    license=license_name[:80] if isinstance(license_name, str) else "Not listed",
                    ram=round(ram, 1), gpu=round(vram, 1), disk=round(disk, 1))
