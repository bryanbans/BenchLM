"""Pure-Python GGUF v2/v3 header inspector for local model files (with GQA KV-head extraction)."""

from __future__ import annotations

import re
from functools import lru_cache
from copy import copy
import struct
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import BinaryIO

GGUF_MAGIC = b"GGUF"

_TYPE_UINT8 = 0
_TYPE_INT8 = 1
_TYPE_UINT16 = 2
_TYPE_INT16 = 3
_TYPE_UINT32 = 4
_TYPE_INT32 = 5
_TYPE_FLOAT32 = 6
_TYPE_BOOL = 7
_TYPE_STRING = 8
_TYPE_ARRAY = 9
_TYPE_UINT64 = 10
_TYPE_INT64 = 11
_TYPE_FLOAT64 = 12

_SCALAR_FMTS: dict[int, str] = {
    _TYPE_UINT8: "<B",
    _TYPE_INT8: "<b",
    _TYPE_UINT16: "<H",
    _TYPE_INT16: "<h",
    _TYPE_UINT32: "<I",
    _TYPE_INT32: "<i",
    _TYPE_FLOAT32: "<f",
    _TYPE_BOOL: "<?",
    _TYPE_UINT64: "<Q",
    _TYPE_INT64: "<q",
    _TYPE_FLOAT64: "<d",
}

# llama.cpp `llama_ftype` values stored in general.file_type.
_FILE_TYPES: dict[int, str] = {
    0: "F32",
    1: "F16",
    2: "Q4_0",
    3: "Q4_1",
    7: "Q8_0",
    8: "Q5_0",
    9: "Q5_1",
    10: "Q2_K",
    11: "Q3_K_S",
    12: "Q3_K_M",
    13: "Q3_K_L",
    14: "Q4_K_S",
    15: "Q4_K_M",
    16: "Q5_K_S",
    17: "Q5_K_M",
    18: "Q6_K",
    19: "IQ2_XXS",
    20: "IQ2_XS",
    21: "Q2_K_S",
    22: "IQ3_XS",
    23: "IQ3_XXS",
    24: "IQ1_S",
    25: "IQ4_NL",
    26: "IQ3_S",
    27: "IQ3_M",
    28: "IQ2_S",
    29: "IQ2_M",
    30: "IQ4_XS",
    31: "IQ1_M",
    32: "BF16",
    33: "Q4_0_4_4",
    34: "Q4_0_4_8",
    35: "Q4_0_8_8",
    36: "TQ1_0",
    37: "TQ2_0",
    38: "MXFP4_MOE",
    39: "NVFP4",
    40: "Q1_0",
    41: "Q2_0",
    42: "F8_E4M3",
}


@dataclass
class GGUFInfo:
    path: str
    filename: str
    size_gb: float
    version: int
    tensor_count: int
    name: str
    architecture: str
    layers: int
    context_length: int
    embedding_length: int
    head_count: int
    head_count_kv: int
    expert_count: int
    quantization: str
    is_vision_projector: bool

    routed_expert_bytes: tuple[int, ...] = ()
    input_embedding_bytes: int = 0
    attention_key_length: int | None = None
    attention_value_length: int | None = None
    split_count: int = 1
    split_no: int = 0
    split_parts: tuple[str, ...] = ()  # every part's path, first part first, when the model is split
    split_missing: int = 0  # parts not found beside the first one

    def to_dict(self) -> dict:
        return asdict(self)


_SPLIT_NAME = re.compile(r"^(?P<prefix>.+)-(?P<no>\d{5})-of-(?P<count>\d{5})\.gguf$", re.I)


def split_part_paths(path: str | Path, count: int | None = None) -> list[Path]:
    """All part paths of a split GGUF named like llama.cpp's `prefix-00001-of-00003.gguf`, existing or not."""
    fp = Path(path)
    match = _SPLIT_NAME.match(fp.name)
    if not match:
        return [fp]
    total = count or int(match["count"])
    if not 1 <= total <= 999:
        return [fp]
    return [fp.with_name(f"{match['prefix']}-{n:05d}-of-{total:05d}.gguf") for n in range(1, total + 1)]


def _read_exact(fh: BinaryIO, n: int) -> bytes:
    buf = fh.read(n)
    if len(buf) != n:
        raise ValueError("Unexpected EOF while reading GGUF header")
    return buf


def _read_string(fh: BinaryIO, max_len: int = 1024 * 1024) -> str:
    (length,) = struct.unpack("<Q", _read_exact(fh, 8))
    if length > max_len:
        fh.seek(length, 1)
        return f"<string:{length}B>"
    return _read_exact(fh, length).decode("utf-8", errors="replace")


def _skip_or_read_value(fh: BinaryIO, vtype: int, keep: bool):
    if vtype in _SCALAR_FMTS:
        fmt = _SCALAR_FMTS[vtype]
        val = struct.unpack(fmt, _read_exact(fh, struct.calcsize(fmt)))[0]
        return val if keep else None
    if vtype == _TYPE_STRING:
        if keep:
            return _read_string(fh)
        (length,) = struct.unpack("<Q", _read_exact(fh, 8))
        fh.seek(length, 1)
        return None
    if vtype == _TYPE_ARRAY:
        elem_type, count = struct.unpack("<IQ", _read_exact(fh, 12))
        if elem_type in _SCALAR_FMTS:
            fh.seek(struct.calcsize(_SCALAR_FMTS[elem_type]) * count, 1)
            return None
        for _ in range(count):
            _skip_or_read_value(fh, elem_type, keep=False)
        return None
    raise ValueError(f"Unsupported GGUF metadata value type: {vtype}")


def inspect_gguf(path: str | Path) -> GGUFInfo:
    """Parse architectural metadata from a local GGUF v2/v3 file header."""
    fp = Path(path).expanduser().resolve()
    if not fp.is_file():
        raise FileNotFoundError(f"GGUF file not found: {fp}")

    size_gb = round(fp.stat().st_size / (1024**3), 2)
    wanted_suffixes = (
        "general.name",
        "general.architecture",
        "general.file_type",
        "general.alignment",
        "split.count",
        "split.no",
        ".block_count",
        ".context_length",
        ".embedding_length",
        ".attention.head_count",
        ".attention.head_count_kv",
        ".attention.key_length",
        ".attention.value_length",
        ".expert_count",
        "clip.projector_type",
    )
    meta: dict[str, object] = {}

    routed_expert_bytes: tuple[int, ...] = ()
    input_embedding_bytes: int = 0
    with fp.open("rb") as fh:
        magic = _read_exact(fh, 4)
        if magic != GGUF_MAGIC:
            raise ValueError(f"Not a valid GGUF file (magic={magic!r})")
        version, tensor_count, kv_count = struct.unpack("<IQQ", _read_exact(fh, 20))
        if version not in (2, 3):
            raise ValueError(f"Unsupported GGUF version: {version}")

        for _ in range(min(kv_count, 4096)):
            key = _read_string(fh, max_len=4096)
            (vtype,) = struct.unpack("<I", _read_exact(fh, 4))
            keep = any(key == s or key.endswith(s) for s in wanted_suffixes)
            val = _skip_or_read_value(fh, vtype, keep=keep)
            if keep and val is not None:
                meta[key] = val

        arch = meta.get("general.architecture")
        block_count = meta.get(f"{arch}.block_count")
        alignment = meta.get("general.alignment", 32)
        if (
            kv_count <= 4096 and meta.get("split.count", 1) == 1
            and isinstance(block_count, int) and 0 < block_count <= 1024
            and isinstance(meta.get(f"{arch}.expert_count"), int)
            and meta[f"{arch}.expert_count"] > 1
            and isinstance(alignment, int) and 0 < alignment <= 4096
        ):
            routed_expert_bytes, input_embedding_bytes = _read_expert_sizes(fh, tensor_count, block_count, alignment, fp.stat().st_size)

    split_count = meta.get("split.count", 1)
    split_no = meta.get("split.no", 0)
    split_count = split_count if isinstance(split_count, int) and 1 <= split_count <= 999 else 1
    split_no = split_no if isinstance(split_no, int) and 0 <= split_no < split_count else 0
    parts: tuple[str, ...] = ()
    missing = 0
    if split_count > 1:
        paths = split_part_paths(fp, split_count)
        if len(paths) == split_count and paths[split_no] == fp:
            parts = tuple(str(p) for p in paths)
            present = [p for p in paths if p.is_file()]
            missing = split_count - len(present)
            size_gb = round(sum(p.stat().st_size for p in present) / (1024**3), 2)
            arch = meta.get("general.architecture")
            block_count = meta.get(f"{arch}.block_count")
            if (split_no == 0 and not missing and isinstance(block_count, int) and 0 < block_count <= 1024
                    and isinstance(meta.get(f"{arch}.expert_count"), int) and meta[f"{arch}.expert_count"] > 1
                    and isinstance(alignment, int) and 0 < alignment <= 4096):
                routed_expert_bytes, input_embedding_bytes = _split_expert_sizes(paths, block_count)

    arch = str(meta.get("general.architecture") or "unknown")
    name = str(meta.get("general.name") or fp.stem)
    layers = int(meta.get(f"{arch}.block_count") or _find_suffix(meta, ".block_count") or 32)
    ctx_len = int(meta.get(f"{arch}.context_length") or _find_suffix(meta, ".context_length") or 8192)
    emb_len = int(meta.get(f"{arch}.embedding_length") or _find_suffix(meta, ".embedding_length") or 4096)
    head_count = int(meta.get(f"{arch}.attention.head_count") or _find_suffix(meta, ".attention.head_count") or 32)
    head_count_kv = int(
        meta.get(f"{arch}.attention.head_count_kv")
        or _find_suffix(meta, ".attention.head_count_kv")
        or max(1, head_count // 4)
    )
    expert_count = int(meta.get(f"{arch}.expert_count") or _find_suffix(meta, ".expert_count") or 0)
    ftype = meta.get("general.file_type")
    quant = _FILE_TYPES.get(int(ftype), "GGUF") if isinstance(ftype, int) else "GGUF"
    is_vision_proj = arch == "clip" or "clip.projector_type" in meta or "mmproj" in fp.name.lower()

    return GGUFInfo(
        path=str(fp),
        filename=fp.name,
        size_gb=size_gb,
        version=version,
        tensor_count=tensor_count,
        name=name,
        architecture=arch,
        layers=layers,
        context_length=ctx_len,
        embedding_length=emb_len,
        head_count=head_count,
        head_count_kv=head_count_kv,
        expert_count=expert_count,
        quantization=quant,
        is_vision_projector=is_vision_proj,
        routed_expert_bytes=routed_expert_bytes,
        input_embedding_bytes=input_embedding_bytes,
        attention_key_length=meta.get(f"{arch}.attention.key_length"),
        attention_value_length=meta.get(f"{arch}.attention.value_length"),
        split_count=split_count,
        split_no=split_no,
        split_parts=parts,
        split_missing=missing,
    )


def _split_expert_sizes(paths: list[Path], layers: int) -> tuple[tuple[int, ...], int]:
    """Sum routed expert sizes across every part of a split model."""
    totals = [0] * layers
    embedding = 0
    for path in paths:
        with path.open("rb") as fh:
            if _read_exact(fh, 4) != GGUF_MAGIC:
                return (), 0
            version, tensor_count, kv_count = struct.unpack("<IQQ", _read_exact(fh, 20))
            if version not in (2, 3) or kv_count > 4096:
                return (), 0
            alignment = 32
            for _ in range(kv_count):
                key = _read_string(fh, max_len=4096)
                (vtype,) = struct.unpack("<I", _read_exact(fh, 4))
                value = _skip_or_read_value(fh, vtype, keep=key == "general.alignment")
                if key == "general.alignment" and isinstance(value, int) and 0 < value <= 4096:
                    alignment = value
            part, part_embedding = _read_expert_sizes(fh, tensor_count, layers, alignment, path.stat().st_size,
                                                      allow_empty=True)
            if part is None:
                return (), 0
            totals = [a + b for a, b in zip(totals, part or [0] * layers)]
            embedding += part_embedding
    return (tuple(totals), embedding) if any(totals) else ((), 0)


_ROUTED_EXPERT_TENSOR = re.compile(r"blk\.(\d+)\.ffn_.*_exps\.")


def _read_expert_sizes(
    fh: BinaryIO, tensor_count: int, layers: int, alignment: int, file_size: int, allow_empty: bool = False,
):
    """Read routed expert allocation sizes from the aligned tensor directory.

    With ``allow_empty`` (one part of a split model) a part without expert tensors returns zeros, and an
    unreadable directory returns (None, 0) so the caller can give up on the whole model.
    """
    bad = (None, 0) if allow_empty else ((), 0)
    if not 0 < tensor_count <= 100_000:
        return bad
    tensors: list[tuple[int, int | None, bool]] = []
    try:
        for _ in range(tensor_count):
            name = _read_string(fh, max_len=4096)
            (dimensions,) = struct.unpack("<I", _read_exact(fh, 4))
            if not 0 < dimensions <= 4:
                return bad
            fh.seek(dimensions * 8 + 4, 1)  # dimensions and tensor type
            (offset,) = struct.unpack("<Q", _read_exact(fh, 8))
            match = _ROUTED_EXPERT_TENSOR.match(name)
            layer = int(match[1]) if match else None
            if layer is not None and layer >= layers:
                return bad
            tensors.append((offset, layer, name == "token_embd.weight"))
    except ValueError:
        return bad

    data_start = ((fh.tell() + alignment - 1) // alignment) * alignment
    data_size = file_size - data_start
    tensors.sort(key=lambda tensor: tensor[0])
    if tensors[0][0] != 0:
        return bad
    totals = [0] * layers
    embedding = 0
    for (offset, layer, is_embedding), (next_offset, _, _) in zip(tensors, tensors[1:] + [(data_size, None, False)]):
        if offset % alignment or not offset < next_offset <= data_size:
            return bad
        if is_embedding:
            embedding = next_offset - offset
        if layer is not None:
            totals[layer] += next_offset - offset
    if allow_empty:
        return tuple(totals), embedding
    return (tuple(totals), embedding) if any(totals) else ((), 0)


def _find_suffix(meta: dict[str, object], suffix: str) -> object | None:
    for k, v in meta.items():
        if k.endswith(suffix):
            return v
    return None


def file_identity(path):
    if not path:
        return None
    path = Path(path).resolve()
    stat = path.stat()
    return path, stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


@lru_cache(maxsize=64)
def _cached_header(identity):
    # Cache only small parsed headers. No open handles or mapped model weights.
    return inspect_gguf(identity[0])


def scan_local_ggufs(directory: str | Path) -> list[GGUFInfo]:
    """Scan a directory recursively for valid .gguf files and parse their headers."""
    root = Path(directory).expanduser()
    if not root.exists():
        return []
    found: list[GGUFInfo] = []
    for fp in sorted(root.rglob("*.gguf")):
        try:
            info = copy(_cached_header(file_identity(fp)))
            # The cache key covers only this file. Read again when another part was added or removed.
            parts = getattr(info, "split_parts", ())
            if parts and (info.split_missing or not all(Path(p).is_file() for p in parts)):
                info = inspect_gguf(fp)
        except (OSError, ValueError):
            continue
        # A split model is listed once, by its first part, and only when every part is present.
        if getattr(info, "split_count", 1) > 1 and (info.split_no != 0 or not info.split_parts or info.split_missing):
            continue
        found.append(info)
    return found
