import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

from vulcaris.tempclean import STALE_SUFFIX, sweep, sweep_in_background


def bundle(root: Path, name: str, *, ours: bool = True, age_s: float = 3600) -> Path:
    folder = root / name
    (folder / "benchlm").mkdir(parents=True)
    if ours:
        (folder / "benchlm" / "manifest.json").write_text("{}")
    (folder / "python312.dll").write_bytes(b"x" * 1000)
    old = time.time() - age_s
    os.utime(folder, (old, old))
    return folder


class TempCleanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_recognizes_vulcaris_bundles(self) -> None:
        stale = bundle(self.root, "_MEI5011")
        (stale / "benchlm").rename(stale / "vulcaris")
        old = time.time() - 3600
        os.utime(stale, (old, old))
        self.assertEqual(sweep(self.root)["removed"], 1)
        self.assertFalse(stale.exists())

    def test_removes_only_stale_benchlm_bundles(self) -> None:
        stale = bundle(self.root, "_MEI1001")
        current = bundle(self.root, "_MEI1002")
        fresh = bundle(self.root, "_MEI1003", age_s=5)
        other = bundle(self.root, "_MEI1004", ours=False)
        (self.root / "_MEI1005").write_text("not a folder")
        result = sweep(self.root, current)
        self.assertFalse(stale.exists())
        self.assertTrue(current.exists() and fresh.exists() and other.exists())
        self.assertEqual(result["removed"], 1)
        self.assertGreaterEqual(result["bytes_freed"], 1000)

    def test_removes_empty_benchlm_skeletons_but_not_other_apps(self) -> None:
        skeleton = self.root / "_MEI4001"
        (skeleton / "benchlm" / "ui").mkdir(parents=True)
        old = time.time() - 3600
        os.utime(skeleton, (old, old))
        foreign = bundle(self.root, "_MEI4002", ours=False)
        self.assertEqual(sweep(self.root)["removed"], 1)
        self.assertFalse(skeleton.exists())
        self.assertTrue(foreign.exists())

    def test_finishes_an_interrupted_removal(self) -> None:
        half = self.root / ("_MEI2001" + STALE_SUFFIX)
        half.mkdir()
        (half / "leftover").write_text("x")
        self.assertEqual(sweep(self.root)["removed"], 1)
        self.assertFalse(half.exists())

    @unittest.skipUnless(sys.platform == "win32", "Windows refuses to rename a folder with open files")
    def test_folder_in_use_is_left_alone(self) -> None:
        busy = bundle(self.root, "_MEI3001")
        with open(busy / "python312.dll", "rb"):
            result = sweep(self.root)
        self.assertTrue((busy / "python312.dll").is_file())
        self.assertEqual(result["removed"], 0)

    def test_source_checkouts_do_not_sweep(self) -> None:
        self.assertIsNone(sweep_in_background())


if __name__ == "__main__":
    unittest.main()
