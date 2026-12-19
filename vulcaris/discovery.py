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

from vulcaris.airlock import AIRLOCK
from vulcaris.models import ModelSpec

REPO = re.compile(r"[A-Za-z0-9][\w.-]{0,63}/[A-Za-z0-9][\w.-]{0,95}", re.ASCII)
# A file at the top level or in one folder, such as Q4_K_M/model-Q4_K_M-00001-of-00002.gguf.
_PATH = re.compile(r"(?:(?P<dir>[A-Za-z0-9][\w.-]{0,95})/)?(?P<name>[A-Za-z0-9][\w.-]{0,140}\.gguf)", re.ASCII)
_SPLIT = re.compile(r"^(?P<prefix>.+)-(?P<no>\d{5})-of-(?P<count>\d{5})\.gguf$", re.I)
_QUANT = re.compile(r"(?:^|[-_.])(?P<q>(?:UD-)?(?:IQ[1-4]_(?:XXS|XS|NL|S|M)|Q[2-8]_K(?:_XL|_[SML])?|Q[4-8]_[01]|Q[12]_0|MXFP4|NVFP4|F8_E4M3|BF16|F16))"
                    r"(?=[-_.](?:\d{5}-of-\d{5}\.)?gguf$|\.gguf$|-\d{5}-of-\d{5}\.gguf$)", re.I)
MAX_BODY = 2_000_000
MAX_PARTS = 64

# Run end to end in Vulcaris on Windows: the curated catalog, plus Hub downloads checked for v0.33.0.
TESTED_ARCHITECTURES = frozenset({"qwen2", "qwen3moe", "gemma3", "qwen3", "llama", "gpt-oss"})
# Text architectures the pinned engine runs and Vulcaris can plan from header metadata. Not yet tested here.
EXPERIMENTAL_ARCHITECTURES = frozenset({
    "gemma2", "phi3", "mistral", "smollm3", "glm4", "glm4moe", "granite",
    "granitemoe", "olmo2", "olmoe", "deepseek2", "exaone4", "ernie4_5", "ernie4_5-moe", "qwen2moe", "seed_oss",
    "hunyuan-dense", "hunyuan-moe", "cohere2", "command-r", "phimoe", "minicpm", "stablelm", "starcoder2",
})
# Quality order, best first. Q8_0 and 16-bit files are near lossless but slow, so they are never the
# automatic pick for a GPU that has room for Q6_K.
_QUALITY = ["Q6_K", "Q5_K_M", "Q5_K_S", "Q5_K_L", "Q4_K_M", "Q4_K_L", "Q4_K_XL", "IQ4_XS", "Q4_K_S", "IQ4_NL",
            "Q4_0", "Q4_1", "Q5_0", "Q5_1", "Q3_K_XL", "Q3_K_L", "Q3_K_M", "IQ3_M", "IQ3_S", "Q3_K_S", "IQ3_XS",
            "IQ3_XXS", "Q2_K_XL", "Q2_K_L", "Q2_K", "IQ2_M", "IQ2_S", "IQ2_XS", "IQ2_XXS", "IQ1_M", "IQ1_S",
            "Q2_0", "Q1_0", "Q8_0", "MXFP4", "NVFP4", "F8_E4M3", "BF16", "F16"]
_LOW = ("Q1", "Q2", "IQ2", "IQ1", "Q3", "IQ3")


def _is_low(label: str) -> bool:
    return label.upper().removeprefix("UD-").startswith(_LOW)


def quant_rank(label: str) -> int:
    base = label.upper().removeprefix("UD-")
    return _QUALITY.index(base) if base in _QUALITY else len(_QUALITY)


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
class HubPart:
    remote: str  # path in the repository
    local: str  # file name in the models folder
    sha256: str
    size: int
    index: int  # 0 for a single file or the first part


@dataclass(frozen=True)
class HubModel(ModelSpec):
    revision: str = ""
    remote_file: str = ""
    file_bytes: int = 0
    parts: tuple[HubPart, ...] = ()
    license: str = ""

    @property
    def url(self):
        return self.url_for(self.parts[0].local)

    def part(self, local: str) -> HubPart:
        for part in self.parts:
            if part.local == local:
                return part
        raise ValueError("This file was not part of the reviewed model.")

    def url_for(self, local: str) -> str:
        return f"https://huggingface.co/{self.hf_repo}/resolve/{self.revision}/{self.part(local).remote}"


def _candidates(siblings):
    """Group the repository's GGUF files into downloadable models: single files and complete split sets."""
    singles, splits = [], {}
    for row in siblings:
        if not isinstance(row, dict):
            continue
        path, size, lfs = row.get("rfilename"), row.get("size"), row.get("lfs")
        match = isinstance(path, str) and path.isascii() and _PATH.fullmatch(path)
        if not match or ".." in path or re.search(r"mmproj|adapter|imatrix|lora", path, re.I):
            continue
        if type(size) is not int or not 2**20 <= size <= 256 * 2**30 or not isinstance(lfs, dict):
            continue
        digest = lfs.get("sha256")
        if lfs.get("size") != size or not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
            continue
        name = match["name"]
        quant = _QUANT.search(name)
        if not quant:
            continue
        entry = (path, name, size, digest, quant["q"].upper())
        split = _SPLIT.match(name)
        if split:
            key = (match["dir"], split["prefix"], int(split["count"]))
            splits.setdefault(key, {})[int(split["no"])] = entry
        elif not re.search(r"-\d{5}-of-", name):
            singles.append([entry])
    groups = list(singles)
    for (_, _, count), parts in splits.items():
        if 2 <= count <= MAX_PARTS and sorted(parts) == list(range(1, count + 1)):
            group = [parts[n] for n in range(1, count + 1)]
            if len({e[4] for e in group}) == 1:
                groups.append(group)
    return groups


def recommend(files):
    """Pick one file: the best quality that fits on the GPU, else the best balance that fits at all."""
    usable = [f for f in files if f["available"]]
    if not usable:
        return None, ""
    # Below 4 bits accuracy drops quickly, so a lower-precision file is never picked just to stay on the GPU.
    on_gpu = [f for f in usable if f["tier"] == "GPU" and not _is_low(f["quant"]) and quant_rank(f["quant"]) < quant_rank("Q8_0")]
    if on_gpu:
        pick = min(on_gpu, key=lambda f: (quant_rank(f["quant"]), f["size"]))
        return pick, "Best quality that fits on your GPU"
    # Part of the model runs from RAM, so a smaller file is faster. Prefer Q4_K_M quality or close to it.
    balanced = [f for f in usable if not _is_low(f["quant"]) and quant_rank(f["quant"]) < quant_rank("Q8_0")]
    if balanced:
        pick = min(balanced, key=lambda f: (abs(quant_rank(f["quant"]) - quant_rank("Q4_K_M")), f["size"]))
        return pick, "Good balance of quality and speed when part of the model runs from RAM"
    pick = max(usable, key=lambda f: (-quant_rank(f["quant"]), f["size"]))
    return pick, "The highest quality that fits. Lower-precision files lose more accuracy"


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
        if (arch not in TESTED_ARCHITECTURES | EXPERIMENTAL_ARCHITECTURES
                or re.search(r"vision|[-_.]vl[-_.]|embed|rerank|llava", repo, re.I)):
            raise ValueError("Choose a supported text GGUF. For images, use the curated vision catalog.")
        disk = shutil.disk_usage(directory).free / 2**30
        ram = max(0, hardware.ram_available_gb - 2)
        vram = max([0] + [g.vram_free_gb for g in hardware.gpus if gpu and not g.shared_memory])
        vram = max(0, vram - reserve - 1)
        license_text = license_name[:80] if isinstance(license_name, str) else ""
        results = []
        seen = set()
        # Visit Q4_K_M first, then by quality, so a duplicate keeps its most common label.
        for group in sorted(_candidates(siblings), key=lambda g: (g[0][4] != "Q4_K_M", quant_rank(g[0][4]))):
            digests = tuple(e[3] for e in group)
            # Publishers may offer the same bytes under several quantization labels.
            if digests in seen or (len(group) == 1 and any(digests[0] in d for d in seen)):
                continue
            seen.add(digests)
            first = group[0]
            size = sum(e[2] for e in group)
            gb = size / 2**30
            quant = first[4]
            prefix = "hf-" + first[3][:16] + "-"
            parts = tuple(HubPart(e[0], prefix + e[1], e[3], e[2], i) for i, e in enumerate(group))
            dest = parts[0].local
            label = first[1] if len(group) == 1 else _SPLIT.match(first[1])["prefix"] + ".gguf"
            key = "hub:" + revision + ":" + first[3]
            model = HubModel(key, label, arch, "unknown", quant, gb, 0, 0, ("chat",),
                             "Community GGUF", repo, dest, sha256=first[3], revision=revision,
                             remote_file=first[0], file_bytes=first[2], source="hub", parts=parts,
                             license=license_text)
            # A screening estimate only. Final layer and KV planning needs the downloaded header.
            fits = gb + 1.5 <= ram + vram
            tier = "GPU" if gb + 1.5 <= vram else ("GPU + RAM" if vram else "RAM")
            reason = ("Already on disk" if any((directory / p.local).exists() for p in parts) else
                      "Low disk space" if disk < gb + 1.5 else "Tight memory" if not fits else "")
            if not reason:
                with self._lock:
                    self._files[key] = model
                    if len(self._files) > 256:
                        self._files.popitem(last=False)
            results.append(dict(id=key, name=label, quant=quant, size=round(gb, 2), sha256=first[3],
                                parts=len(parts), part_sha256=[p.sha256 for p in parts], low_precision=_is_low(quant),
                                tier=tier, reason=reason, available=not reason))
        pick, why = recommend(results)
        results.sort(key=lambda x: (x is not pick, not x["available"], x["tier"] != "GPU",
                                    quant_rank(x["quant"]), x["size"]))
        if pick:
            pick["recommended"] = why
        return dict(repo=repo, revision=revision, architecture=arch, files=results[:16],
                    architecture_status="tested" if arch in TESTED_ARCHITECTURES else "experimental",
                    license=license_text or "Not listed",
                    ram=round(ram, 1), gpu=round(vram, 1), disk=round(disk, 1))
