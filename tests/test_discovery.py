import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from vulcaris import discovery as hub


def artifact(label, char="b"):
    size = 2**29
    return dict(rfilename="test-" + label + ".gguf", size=size,
                lfs=dict(size=size, sha256=char * 64))


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.service = hub.Discovery()
        self.device = SimpleNamespace(ram_available_gb=8, gpus=[
            SimpleNamespace(vram_free_gb=6, shared_memory=False)])
        self.data = dict(id="org/test", sha="a"*40, gguf=dict(architecture="qwen2"),
                         siblings=[artifact("Q4_K_L"), artifact("Q4_K_M"), artifact("Q8_0","c")])

    def review(self, **kwargs):
        with patch.object(hub, "_read", return_value=self.data):
            return self.service.review("org/test", self.device, self.path, **kwargs)["files"]

    def test_aliases_and_pin(self):
        rows = self.review()
        self.assertEqual([r["quant"] for r in rows], ["Q4_K_M", "Q8_0"])
        model = self.service.selected(rows[0]["id"])
        self.assertEqual(model.url, "https://huggingface.co/org/test/resolve/"+"a"*40+"/test-Q4_K_M.gguf")
        self.assertEqual(model.sha256, "b"*64)

    def test_memory(self):
        self.assertEqual(self.review()[0]["tier"], "GPU")
        self.assertEqual(self.review(reserve=5)[0]["tier"], "RAM")
        self.assertEqual(self.review(gpu=False)[0]["tier"], "RAM")
        self.device.gpus[0].shared_memory = True
        self.device.ram_available_gb = 3
        self.assertEqual(self.review()[0]["reason"], "Tight memory")

    def test_invalid_files(self):
        self.data["siblings"] = [artifact("../Q4_0"), artifact("00001-of-00002-Q4_0"),
                                 artifact("Q4_K_M","z"), artifact("adapter-Q4_0")]
        self.assertEqual(self.review(), [])
        with self.assertRaises(ValueError):
            self.service.selected("https://example.org")

    def test_metadata(self):
        for field, value in [("private", True), ("sha", "main"), ("gguf", {"architecture":"unknown"})]:
            with patch.dict(self.data, {field:value}), self.assertRaises(ValueError):
                self.review()

    def test_lock(self):
        with patch.object(hub, "AIRLOCK", locked=True), patch.object(hub, "build_opener") as opener:
            with self.assertRaises(ValueError):
                hub.search("Qwen")
            opener.assert_not_called()

    def test_corrupt_download_and_existing_file(self):
        from io import BytesIO
        from vulcaris.downloader import download_file

        model = self.service.selected(self.review()[0]["id"])
        dest = self.path / model.default_filename
        response = BytesIO(b"corrupt")
        response.headers = {}
        with patch("urllib.request.urlopen", return_value=response), patch("vulcaris.downloader.AIRLOCK", locked=False):
            with self.assertRaisesRegex(ValueError, "did not match its expected SHA-256"):
                download_file(model.url, dest, expected_sha256=model.sha256, hub=model)
            self.assertFalse(dest.exists())
            self.assertFalse(dest.with_suffix(".gguf.part").exists())
            dest.write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError, "Existing model"):
                download_file(model.url, dest, expected_sha256=model.sha256, hub=model)
            self.assertEqual(dest.read_bytes(), b"keep")
