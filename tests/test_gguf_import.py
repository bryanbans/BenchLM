"""Tests for opening user-supplied GGUF files: pre-launch checks, import, and failure explanations."""

from __future__ import annotations

import json
import struct
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from vulcaris.engine import BenchEngine
from vulcaris.gguf import GGUF_MAGIC, inspect_gguf
from vulcaris.gguf_check import check_gguf, explain_engine_failure, split_parts
from vulcaris.hardware import HardwareProfile
from vulcaris.storage import BenchConfig

STR, U32, ARR = 8, 4, 9


def _s(text: str) -> bytes:
    raw = text.encode()
    return struct.pack("<Q", len(raw)) + raw


def write_gguf(
    path: Path,
    *,
    arch: str = "qwen2",
    file_type: int | None = 15,
    tensor_type: int = 12,
    tensors: int = 4,
    elements: int = 256 * 64,
    tokenizer: bool = True,
    chat_template: bool = True,
    version: int = 3,
    extra: list[tuple[str, int, bytes]] | None = None,
    truncate: int = 0,
    embedding: int = 2048,
) -> Path:
    """Write a small but structurally complete GGUF: metadata, tensor directory, aligned data."""
    kvs: list[tuple[str, int, bytes]] = [("general.architecture", STR, _s(arch)), ("general.name", STR, _s(path.stem))]
    if file_type is not None:
        kvs.append(("general.file_type", U32, struct.pack("<I", file_type)))
    if arch != "clip":
        kvs += [
            (f"{arch}.block_count", U32, struct.pack("<I", 4)),
            (f"{arch}.context_length", U32, struct.pack("<I", 32768)),
            (f"{arch}.embedding_length", U32, struct.pack("<I", embedding)),
            (f"{arch}.attention.head_count", U32, struct.pack("<I", 16)),
            (f"{arch}.attention.head_count_kv", U32, struct.pack("<I", 4)),
        ]
    if tokenizer:
        kvs.append(("tokenizer.ggml.model", STR, _s("gpt2")))
        kvs.append(("tokenizer.ggml.tokens", ARR, struct.pack("<IQ", STR, 2) + _s("a") + _s("b")))
    if chat_template:
        kvs.append(("tokenizer.chat_template", STR, _s("{{ messages }}")))
    kvs += extra or []

    sizes = {12: (256, 144), 2: (32, 18), 0: (1, 4), 31: (32, 18), 10: (256, 84), 99: (1, 1),
             40: (64, 36), 41: (128, 18), 42: (64, 18), 43: (1, 1)}
    block, block_bytes = sizes[tensor_type]
    nbytes = elements // block * block_bytes
    buf = bytearray(GGUF_MAGIC + struct.pack("<IQQ", version, tensors, len(kvs)))
    for key, vtype, value in kvs:
        buf += _s(key) + struct.pack("<I", vtype) + value
    offset = 0
    for i in range(tensors):
        buf += _s(f"blk.{i}.attn_q.weight") + struct.pack("<I", 1) + struct.pack("<Q", elements)
        buf += struct.pack("<IQ", tensor_type, offset)
        offset += (nbytes + 31) // 32 * 32
    buf += bytes(-len(buf) % 32)
    buf += bytes(offset)
    path.write_bytes(bytes(buf[: len(buf) - truncate] if truncate else buf))
    return path


def hw(vram: float = 16.0, ram: float = 32.0, engine: str | None = "/opt/llama/llama-server") -> HardwareProfile:
    return HardwareProfile(
        os_name="Windows", cpu_name="Test CPU", cpu_cores=8, ram_total_gb=ram, ram_available_gb=ram,
        gpu_name="Test GPU", gpu_vram_gb=vram, gpu_backend="cuda", disk_free_gb=500.0,
        disk_path="/", llama_server_path=engine,
    )


def status_of(report: dict, check_id: str) -> str | None:
    return next((c["status"] for c in report["checks"] if c["id"] == check_id), None)


class GGUFCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_healthy_model_is_ready(self) -> None:
        report = check_gguf(write_gguf(self.dir / "good-q4_k_m.gguf"), hw())
        self.assertTrue(report["can_launch"], report["summary"])
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["model"]["quantization"], "Q4_K_M")
        self.assertEqual(status_of(report, "memory"), "pass")

    def test_truncated_download_names_the_missing_bytes(self) -> None:
        report = check_gguf(write_gguf(self.dir / "cut.gguf", truncate=4000), hw())
        self.assertFalse(report["file_ok"])
        self.assertEqual(status_of(report, "integrity"), "fail")
        self.assertIn("Download", report["summary"])

    def test_partial_download_extension_is_caught_before_parsing(self) -> None:
        path = self.dir / "model.gguf.part"
        path.write_bytes(b"GGUF")
        self.assertIn("hasn't finished", check_gguf(path, hw())["summary"])

    def test_safetensors_points_to_a_gguf_version(self) -> None:
        path = self.dir / "model.safetensors"
        path.write_bytes(b"{}")
        report = check_gguf(path, hw())
        self.assertFalse(report["file_ok"])
        self.assertIn("GGUF version", report["checks"][0]["next_step"])

    def test_projector_opened_alone_is_explained(self) -> None:
        path = write_gguf(self.dir / "mmproj-model-f16.gguf", arch="clip", file_type=1, tensor_type=0, elements=64)
        report = check_gguf(path, hw())
        self.assertIn("vision projector", report["summary"])

    def test_embedding_model_is_not_offered_for_chat(self) -> None:
        report = check_gguf(write_gguf(self.dir / "nomic-embed.gguf", arch="nomic-bert"), hw())
        self.assertIn("embedding model", report["summary"])

    def test_retired_arm_repack_format_is_blocked_with_next_step(self) -> None:
        report = check_gguf(write_gguf(self.dir / "q4_0_4_4.gguf", file_type=33, tensor_type=31), hw())
        self.assertFalse(report["file_ok"])
        fail = next(c for c in report["checks"] if c["status"] == "fail")
        self.assertIn("Q4_0_4_4", fail["title"])
        self.assertIn("Q4_0", fail["next_step"])

    def test_unknown_tensor_type_warns_and_lets_the_engine_decide(self) -> None:
        report = check_gguf(write_gguf(self.dir / "odd.gguf", tensor_type=99, file_type=None), hw())
        self.assertEqual(status_of(report, "quantization"), "warn")
        self.assertTrue(report["file_ok"])

    def test_formats_added_in_engine_b13171_are_recognized(self) -> None:
        for ttype, ftype, label in ((40, 39, "NVFP4"), (41, 40, "Q1_0"), (42, 41, "Q2_0"), (43, 42, "F8_E4M3")):
            path = write_gguf(self.dir / f"m-{label}.gguf", tensor_type=ttype, file_type=ftype)
            report = check_gguf(path, hw())
            self.assertNotIn(status_of(report, "quantization"), ("fail",), label)
            self.assertEqual(inspect_gguf(path).quantization, label)
            self.assertEqual(status_of(report, "integrity"), "pass", label)

    def test_missing_tokenizer_is_blocked(self) -> None:
        report = check_gguf(write_gguf(self.dir / "notok.gguf", tokenizer=False), hw())
        self.assertEqual(status_of(report, "tokenizer"), "fail")

    def test_missing_chat_template_warns(self) -> None:
        report = check_gguf(write_gguf(self.dir / "base.gguf", chat_template=False), hw())
        self.assertTrue(report["can_launch"])
        self.assertEqual(status_of(report, "tokenizer"), "warn")

    def test_unverified_architecture_warns_instead_of_blocking(self) -> None:
        report = check_gguf(write_gguf(self.dir / "future.gguf", arch="futurenet9"), hw())
        self.assertTrue(report["can_launch"])
        self.assertEqual(status_of(report, "architecture"), "warn")

    def test_gguf_v1_is_explained(self) -> None:
        report = check_gguf(write_gguf(self.dir / "old.gguf", version=1), hw())
        self.assertIn("version 1", report["summary"])

    def test_low_precision_warns(self) -> None:
        report = check_gguf(write_gguf(self.dir / "tiny-q2_k.gguf", file_type=10, tensor_type=10), hw())
        self.assertEqual(status_of(report, "quantization"), "warn")

    def test_quantization_derived_from_tensors_when_file_type_missing(self) -> None:
        report = check_gguf(write_gguf(self.dir / "nofiletype.gguf", file_type=None, tensor_type=2), hw())
        self.assertEqual(report["model"]["quantization"], "Q4_0")

    def test_missing_engine_blocks_launch_but_not_import(self) -> None:
        report = check_gguf(write_gguf(self.dir / "good.gguf"), hw(engine=None))
        self.assertTrue(report["file_ok"])
        self.assertFalse(report["can_launch"])
        self.assertEqual(next(c for c in report["checks"] if c["id"] == "engine")["action"], {"kind": "setup_engine"})

    def test_not_enough_memory_reports_need_and_have(self) -> None:
        path = write_gguf(self.dir / "huge.gguf")
        with patch("vulcaris.gguf_check.model_from_gguf") as spec:
            from vulcaris.models import model_from_gguf as real
            spec.side_effect = lambda info: replace(real(info), size_gb=900.0)
            report = check_gguf(path, replace(hw(vram=8, ram=16), disk_free_gb=20))
        self.assertEqual(status_of(report, "memory"), "fail")
        self.assertIn("needs about", next(c for c in report["checks"] if c["id"] == "memory")["detail"])

    def test_split_model_requires_first_part_and_all_parts(self) -> None:
        extra = [("split.count", 2, struct.pack("<H", 3))]
        first = write_gguf(self.dir / "big-00001-of-00003.gguf",
                           extra=extra + [("split.no", 2, struct.pack("<H", 0))])
        second = write_gguf(self.dir / "big-00002-of-00003.gguf",
                            extra=extra + [("split.no", 2, struct.pack("<H", 1))])
        self.assertEqual(split_parts(first)[1], 3)

        report = check_gguf(first, hw())
        self.assertIn("missing", report["summary"])
        self.assertIn("big-00003-of-00003.gguf", report["checks"][-1]["detail"])

        report = check_gguf(second, hw())
        self.assertIn("part 2 of 3", report["summary"])
        self.assertEqual(report["checks"][-1]["action"], {"kind": "open_path", "path": str(first)})

        write_gguf(self.dir / "big-00003-of-00003.gguf", extra=extra + [("split.no", 2, struct.pack("<H", 2))])
        report = check_gguf(first, hw())
        self.assertTrue(report["can_launch"], report["summary"])
        self.assertEqual(report["model"]["parts"], 3)

    def test_vision_projector_is_found_and_checked(self) -> None:
        model = write_gguf(self.dir / "qwen2-vl-7b-q4_k_m.gguf", arch="qwen2vl")
        report = check_gguf(model, hw())
        self.assertEqual(status_of(report, "projector"), "warn")

        dim = [("clip.vision.projection_dim", U32, struct.pack("<I", 2048))]
        write_gguf(self.dir / "mmproj-qwen2-vl-7b-f16.gguf", arch="clip", file_type=1, tensor_type=0,
                   elements=64, extra=dim)
        report = check_gguf(model, hw())
        self.assertEqual(status_of(report, "projector"), "pass")
        self.assertIn("vision", report["model"]["capabilities"])

        wrong = [("clip.vision.projection_dim", U32, struct.pack("<I", 4096))]
        bad = write_gguf(self.dir / "mmproj-other.gguf", arch="clip", file_type=1, tensor_type=0, elements=64, extra=wrong)
        report = check_gguf(model, hw(), mmproj_path=bad)
        self.assertEqual(status_of(report, "projector"), "warn")
        self.assertIsNone(report["projector"])

    def test_quantization_labels_follow_llama_ftype(self) -> None:
        self.assertEqual(inspect_gguf(write_gguf(self.dir / "a.gguf", file_type=30)).quantization, "IQ4_XS")
        self.assertEqual(inspect_gguf(write_gguf(self.dir / "b.gguf", file_type=32, tensor_type=0)).quantization, "BF16")

    def test_engine_logs_are_translated(self) -> None:
        msg = explain_engine_failure(["llama_model_load: error loading model: unknown model architecture: 'newarch'"])
        self.assertIn("newarch", msg)
        self.assertIn("Next step", msg)
        self.assertIsNone(explain_engine_failure(["all good"]))


class ImportFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.models = root / "models"
        self.models.mkdir()
        self.outside = root / "my-models"
        self.outside.mkdir()
        self.env = patch.dict("os.environ", {"VULCARIS_HOME": str(root / "home")})
        self.env.start()

    def tearDown(self) -> None:
        self.env.stop()
        self.tmp.cleanup()

    def _engine(self, imported=None, engine_path="/opt/llama/llama-server") -> BenchEngine:
        cfg = BenchConfig(models_dir=str(self.models), imported_models=imported or [])
        return BenchEngine(hardware=hw(engine=engine_path), config=cfg)

    def test_imported_model_is_listed_and_resolvable(self) -> None:
        path = write_gguf(self.outside / "mine-q4_k_m.gguf")
        engine = self._engine([{"path": str(path), "mmproj_path": None}])
        spec = next(m for m in engine.all_models() if m.source == "imported")
        self.assertEqual(spec.local_path, str(path.resolve()))
        self.assertEqual(engine.resolve_model(spec.id).local_path, spec.local_path)

    def test_moved_import_is_skipped_not_fatal(self) -> None:
        engine = self._engine([{"path": str(self.outside / "gone.gguf"), "mmproj_path": None}])
        self.assertFalse(any(m.source == "imported" for m in engine.all_models()))

    def test_launch_is_stopped_with_reason_before_engine_starts(self) -> None:
        path = write_gguf(self.outside / "cut.gguf", truncate=4000)
        engine = self._engine([{"path": str(path), "mmproj_path": None}])
        with patch("subprocess.Popen") as popen:
            status = engine.launch(f"local:{path.resolve()}", automatic=True)
        popen.assert_not_called()
        self.assertEqual(status["lifecycle"], "error")
        self.assertIn("incomplete", status["last_error"])
        self.assertIn("Next step", status["last_error"])
        self.assertEqual(status["diagnosis"]["status"], "fail")

    def test_server_check_import_and_remove_keep_the_file(self) -> None:
        from vulcaris.server import create_server

        path = write_gguf(self.outside / "keep-me-q4_k_m.gguf")
        engine = self._engine()
        server, engine = create_server(host="127.0.0.1", port=0, engine=engine)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_address[1]}"

        def post(route: str, body: dict) -> tuple[int, dict]:
            req = urllib.request.Request(base + route, json.dumps(body).encode(), {"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req) as resp:
                    return resp.status, json.loads(resp.read())
            except urllib.error.HTTPError as err:
                return err.code, json.loads(err.read())

        try:
            code, report = post("/api/models/check", {"path": str(path)})
            self.assertEqual(code, 200)
            self.assertTrue(report["can_launch"], report["summary"])

            code, body = post("/api/models/import", {"path": str(path)})
            self.assertEqual(code, 200)
            mid = body["model"]["id"]
            self.assertEqual(body["model"]["source"], "imported")

            code, body = post("/api/models/delete", {"model_id": mid})
            self.assertEqual(code, 409)
            self.assertTrue(path.is_file())

            code, body = post("/api/models/forget", {"model_id": mid})
            self.assertEqual(code, 200)
            self.assertTrue(path.is_file())
            self.assertEqual(engine.config.imported_models, [])

            bad = write_gguf(self.outside / "broken.gguf", truncate=4000)
            code, body = post("/api/models/import", {"path": str(bad)})
            self.assertEqual(code, 422)
            self.assertIn("incomplete", body["error"])
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
