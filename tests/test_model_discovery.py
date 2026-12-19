"""Split GGUFs, Hub review grouping, the recommended quantization and download provenance."""

import json
import struct
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vulcaris import discovery as hub
from vulcaris.gguf import GGUF_MAGIC, inspect_gguf, scan_local_ggufs, split_part_paths
from vulcaris.provenance import describe, read_provenance, record_path, write_provenance
from tests.test_gguf_import import U32, _s, write_gguf


def split_kvs(no, count):
    return [("split.no", U32, struct.pack("<I", no)), ("split.count", U32, struct.pack("<I", count)),
            ("split.tensors.count", U32, struct.pack("<I", 4 * count))]


def write_later_part(path, no, count):
    """A later split part as llama-gguf-split writes it: split keys only, then tensors."""
    kvs = split_kvs(no, count)
    buf = bytearray(GGUF_MAGIC + struct.pack("<IQQ", 3, 1, len(kvs)))
    for key, vtype, value in kvs:
        buf += _s(key) + struct.pack("<I", vtype) + value
    buf += _s(f"blk.{no}.attn_k.weight") + struct.pack("<I", 1) + struct.pack("<Q", 256) + struct.pack("<IQ", 0, 0)
    buf += bytes(-len(buf) % 32) + bytes(1024)
    path.write_bytes(bytes(buf))
    return path


def write_split(folder, prefix="model-Q4_K_M", count=3):
    paths = split_part_paths(folder / f"{prefix}-00001-of-{count:05d}.gguf")
    write_gguf(paths[0], extra=split_kvs(0, count))
    for n, path in enumerate(paths[1:], 1):
        write_later_part(path, n, count)
    return paths


class SplitGgufTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_split_model_is_listed_once_with_total_size(self):
        paths = write_split(self.root)
        info = inspect_gguf(paths[0])
        self.assertEqual((info.split_count, info.split_no, info.split_missing), (3, 0, 0))
        # The reader resolves paths, which expands short 8.3 folder names such as RUNNER~1.
        self.assertEqual(info.split_parts, tuple(str(p.resolve()) for p in paths))
        self.assertEqual(info.architecture, "qwen2")
        self.assertEqual(info.size_gb, round(sum(p.stat().st_size for p in paths) / 2**30, 2))
        self.assertEqual(inspect_gguf(paths[1]).split_no, 1)
        found = scan_local_ggufs(self.root)
        self.assertEqual([f.filename for f in found], [paths[0].name])

    def test_incomplete_split_is_hidden_until_complete(self):
        paths = write_split(self.root)
        moved = paths[2].with_name("elsewhere.bin")
        paths[2].rename(moved)
        self.assertEqual(scan_local_ggufs(self.root), [])
        moved.rename(paths[2])
        self.assertEqual(len(scan_local_ggufs(self.root)), 1)

    def test_split_names(self):
        self.assertEqual([p.name for p in split_part_paths("a/m-00002-of-00002.gguf")],
                         ["m-00001-of-00002.gguf", "m-00002-of-00002.gguf"])
        self.assertEqual(split_part_paths("a/model.gguf"), [Path("a/model.gguf")])

    def test_delete_removes_every_part_and_the_record(self):
        from vulcaris.downloader import DownloadManager
        from vulcaris.gguf_check import spec_for_file

        paths = write_split(self.root)
        record_path(paths[0]).write_text("{}", encoding="utf-8")
        other = write_gguf(self.root / "other.gguf")
        result = DownloadManager(self.root).delete_model_files(spec_for_file(paths[0], source="local"))
        self.assertEqual(sorted(result["deleted_files"]), sorted([p.name for p in paths] + [record_path(paths[0]).name]))
        self.assertTrue(other.exists())


def sibling(path, size, digest):
    return dict(rfilename=path, size=size, lfs=dict(size=size, sha256=digest))


class HubReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.service = hub.Discovery()
        self.device = SimpleNamespace(ram_available_gb=40, gpus=[SimpleNamespace(vram_free_gb=10, shared_memory=False)])
        g = 2**30
        self.data = dict(id="org/big", sha="a" * 40, gguf=dict(architecture="glm4"), cardData=dict(license="mit"), siblings=[
            sibling("big-Q4_K_M.gguf", 6 * g, "1" * 64),
            sibling("big-Q2_K.gguf", 3 * g, "2" * 64),
            sibling("Q6_K/big-Q6_K-00001-of-00002.gguf", 5 * g, "3" * 64),
            sibling("Q6_K/big-Q6_K-00002-of-00002.gguf", 4 * g, "4" * 64),
            sibling("Q8_0/big-Q8_0-00001-of-00002.gguf", 7 * g, "5" * 64),  # second part missing
            sibling("big-UD-IQ4_XS.gguf", 5 * g, "6" * 64),
            sibling("mmproj-big-F16.gguf", g, "7" * 64),
            sibling("deep/er/big-Q4_0.gguf", g, "8" * 64),
        ])

    def review(self):
        with patch.object(hub, "_read", return_value=self.data):
            return self.service.review("org/big", self.device, self.path)

    def test_groups_split_sets_and_rejects_incomplete_ones(self):
        result = self.review()
        by_quant = {f["quant"]: f for f in result["files"]}
        self.assertEqual(set(by_quant), {"Q4_K_M", "Q2_K", "Q6_K", "UD-IQ4_XS"})
        q6 = by_quant["Q6_K"]
        self.assertEqual((q6["parts"], q6["size"], q6["name"]), (2, 9.0, "big-Q6_K.gguf"))
        model = self.service.selected(q6["id"])
        self.assertEqual([p.remote for p in model.parts],
                         ["Q6_K/big-Q6_K-00001-of-00002.gguf", "Q6_K/big-Q6_K-00002-of-00002.gguf"])
        # Both parts share one local prefix, so the engine finds part 2 from part 1.
        self.assertEqual([p.local for p in model.parts],
                         ["hf-3333333333333333-big-Q6_K-00001-of-00002.gguf", "hf-3333333333333333-big-Q6_K-00002-of-00002.gguf"])
        self.assertEqual(model.url_for(model.parts[1].local),
                         "https://huggingface.co/org/big/resolve/" + "a" * 40 + "/Q6_K/big-Q6_K-00002-of-00002.gguf")
        self.assertEqual(result["architecture_status"], "experimental")
        self.assertTrue(by_quant["Q2_K"]["low_precision"])

    def test_recommendation(self):
        self.assertEqual(self.review()["files"][0]["quant"], "Q4_K_M")  # Q6_K needs 10.5 of 9 GiB usable
        self.device.gpus[0].vram_free_gb = 12
        files = self.review()["files"]
        self.assertEqual(files[0]["quant"], "Q6_K")
        self.assertEqual(files[0]["recommended"], "Best quality that fits on your GPU")
        # With a small GPU, a 4-bit file that spills to RAM beats a 2-bit file that fits on the GPU.
        self.device.gpus[0].vram_free_gb = 5
        files = self.review()["files"]
        self.assertEqual(files[0]["quant"], "Q4_K_M")
        self.assertIn("part of the model runs from RAM", files[0]["recommended"])
        self.assertEqual(sum(1 for f in files if f.get("recommended")), 1)
        self.assertEqual(hub.recommend([dict(available=True, tier="GPU", quant="Q2_K", size=1)])[0]["quant"], "Q2_K")
        self.assertEqual(hub.recommend([dict(available=False, tier="GPU", quant="Q4_K_M", size=1)]), (None, ""))

    def test_architecture_tiers(self):
        self.data["gguf"] = dict(architecture="qwen3moe")
        self.assertEqual(self.review()["architecture_status"], "tested")
        for arch in ("bert", "mamba", "clip"):
            self.data["gguf"] = dict(architecture=arch)
            with self.assertRaises(ValueError):
                self.review()

    def test_split_download_checks_each_part(self):
        from vulcaris.downloader import download_file

        model = self.service.selected(next(f for f in self.review()["files"] if f["parts"] == 2)["id"])
        second = model.parts[1]
        body = b"x" * 10
        response = BytesIO(body)
        response.headers = {}
        with patch("urllib.request.urlopen", return_value=response), patch("vulcaris.downloader.AIRLOCK", locked=False):
            with self.assertRaisesRegex(ValueError, "did not match its expected SHA-256"):
                download_file(model.url_for(second.local), self.path / second.local,
                              expected_sha256=second.sha256, hub=model)
        with self.assertRaisesRegex(ValueError, "not part of the reviewed model"):
            model.url_for("other.gguf")


class ProvenanceTests(unittest.TestCase):
    def test_hub_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            part = hub.HubPart("Q6_K/m-00001-of-00002.gguf", "hf-1-m-00001-of-00002.gguf", "a" * 64, 5, 0)
            part2 = hub.HubPart("Q6_K/m-00002-of-00002.gguf", "hf-1-m-00002-of-00002.gguf", "b" * 64, 6, 1)
            model = hub.HubModel("hub:x", "m.gguf", "llama", "unknown", "Q6_K", 1, 0, 0, ("chat",), "", "org/m",
                                 part.local, revision="c" * 40, parts=(part, part2), license="mit")
            write_provenance(model, root)
            record = read_provenance(root / part.local)
            self.assertEqual((record["repo"], record["revision"], record["license"], record["verified"]),
                             ("org/m", "c" * 40, "mit", True))
            self.assertEqual([f["remote"] for f in record["files"]], [part.remote, part2.remote])
            self.assertEqual(describe(record),
                             "From org/m at revision cccccccccccc · License: mit · SHA-256 checked · 2 parts")
            self.assertEqual(describe(None), "Source not recorded. Added from disk.")
            record_path(root / part.local).write_text(json.dumps({"kind": "other"}), encoding="utf-8")
            self.assertIsNone(read_provenance(root / part.local))

    def test_catalog_record_and_model_list(self):
        from vulcaris.engine import BenchEngine
        from vulcaris.models import get_model
        from vulcaris.storage import BenchConfig
        from tests.test_benchlm import _mock_hw

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            model = get_model("qwen2.5-coder-1.5b")
            write_gguf(root / model.default_filename)
            write_provenance(model, root)
            engine = BenchEngine(hardware=_mock_hw(8, 16), config=BenchConfig(models_dir=temp))
            listed = next(m for m in engine.all_models() if m.id == model.id)
            self.assertEqual(listed.provenance["kind"], "catalog")
            self.assertTrue(listed.to_dict()["source_note"].startswith("From Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF"))
            write_gguf(root / "mine.gguf")
            mine = next(m for m in engine.all_models() if m.default_filename == "mine.gguf")
            self.assertEqual(mine.to_dict()["source_note"], "Source not recorded. Added from disk.")


if __name__ == "__main__":
    unittest.main()


class CatalogPinTests(unittest.TestCase):
    def test_every_catalog_file_is_pinned_to_a_commit(self) -> None:
        import re
        from vulcaris.downloader import hf_resolve_url
        from vulcaris.models import load_catalog
        for spec in load_catalog():
            self.assertRegex(spec.revision or "", r"^[0-9a-f]{40}$", spec.id)
            url = hf_resolve_url(spec.hf_repo, spec.default_filename, spec.revision)
            self.assertIn(f"/resolve/{spec.revision}/", url)
            self.assertTrue(re.fullmatch(r"[0-9a-f]{64}", spec.sha256 or ""), spec.id)
        self.assertIn("/resolve/main/", hf_resolve_url("org/m", "f.gguf"))

    def test_catalog_source_record_keeps_revision_and_license(self) -> None:
        import tempfile
        from vulcaris.models import load_catalog
        from vulcaris.provenance import read_provenance, write_provenance
        spec = next(s for s in load_catalog() if s.id == "qwen2.5-coder-1.5b")
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            (folder / spec.default_filename).write_bytes(b"x")
            write_provenance(spec, folder)
            record = read_provenance(folder / spec.default_filename)
        self.assertEqual(record["kind"], "catalog")
        self.assertEqual(record["revision"], spec.revision)
        self.assertEqual(record["license"], "apache-2.0")
