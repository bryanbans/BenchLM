"""Installer builds consume the audited release archive and refuse replacements."""
import hashlib
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from vulcaris import __version__


class InstallerTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.out = Path(work.name)
        base = f"Vulcaris-{__version__}-windows-x64"
        self.archive = self.out / (base + ".zip")
        self.exe = self.out / (base + "-setup.exe")
        self.sums = self.out / "windows-SHA256SUMS.txt"
        path = Path(__file__).resolve().parents[1] / "packaging/build_installer.py"
        self.build = runpy.run_path(str(path))["build"]
        with zipfile.ZipFile(self.archive, "w") as z:
            for name in ("LICENSE", "licenses/sample/LICENSE", "Vulcaris.exe", "vulcaris-cli.exe",
                         "BUNDLED-MODULES.txt", "WINDOWS-NOTICES.md"):
                z.writestr(name, name)
        self.line = hashlib.sha256(self.archive.read_bytes()).hexdigest() + "  " + self.archive.name
        self.sums.write_bytes((self.line + "\n").encode())

    def test_tampered_archive_and_existing_installer_stop_before_compiling(self):
        with patch("subprocess.run") as compiler:
            self.exe.write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                self.build(Path("ISCC.exe"), self.out)
            self.archive.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                self.build(Path("ISCC.exe"), self.out)
            self.assertEqual(self.exe.read_bytes(), b"existing")
            compiler.assert_not_called()

    def test_payload_and_both_checksums(self):
        def compile_fixture(command, check):
            self.assertTrue(check)
            payload = Path(next(x.split("=", 1)[1] for x in command if x.startswith("/DPayload=")))
            with zipfile.ZipFile(self.archive) as z:
                for name in z.namelist():
                    self.assertEqual((payload / name).read_bytes(), z.read(name))
            self.exe.write_bytes(b"fixture")

        with patch("subprocess.run", side_effect=compile_fixture):
            self.build(Path("ISCC.exe"), self.out)
        expected = hashlib.sha256(b"fixture").hexdigest() + "  " + self.exe.name
        self.assertEqual(self.sums.read_text().splitlines(), [self.line, expected])
