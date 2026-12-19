import base64
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from vulcaris import updates as u


class WindowsUpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        for target, kw in (("vulcaris_home", dict(return_value=self.home)),
                           ("installed", dict(return_value=True)),
                           ("AIRLOCK", dict(locked=False))):
            mock = patch.object(u, target, **kw)
            mock.start()
            self.addCleanup(mock.stop)
        self.manager = u.Updates()

    def test_stable_upgrades_only(self):
        with patch.object(u, "__version__", "1.9.0"):
            for tag in ("v1.9.0", "v1.8.0", "v1.10.0"):
                info = dict(tag_name=tag, draft=False, prerelease=False)
                self.assertEqual(u.candidate(info), tag if tag == "v1.10.0" else None)
            for changes in (dict(prerelease=True), dict(draft=True), dict(tag_name="../bad"),
                            dict(tag_name="v1.10.0-rc1"), dict(tag_name="v01.10.0")):
                with self.assertRaises(ValueError):
                    u.candidate({**info, **changes})

    @unittest.skipUnless(sys.platform == "win32", "Windows CryptoAPI")
    def test_publisher_signature(self):
        signature = base64.b64decode("R8zCcyemlaG8FRXB4/J3pT4zClrpB1e73nivQUP838CDou4xWJoS+RRuGbXBNK65U8/jdTJI9xY0yKrJVUyhA0+QyBaphmFMHgwbehq6poqtA5LjJsBILuOW8JavrJTPPukRT5OcJcF+XX/24CTB6W6ySLfED7mmvRgXj0yRNu7s1SiHGVRXTaPdhDX1HQBux/eie8I61qtwKUREe86zsl3MzfgOnm7RQAHAp7qIHulUKQjlUwQh8MXb/1jV2gtrVECxmFybSMyHo2hRAXIx2N2VK17ASRa89CG0J95/1kU3FAsmPuMOQmtzHqMk/m2rbaqNUJtV1zNidrg4IibcJmpLUVMpFgwfNAZbUcxfvoJN/Hlm04eFYXaeU5X8p+WeN8hYqkXcz4jJLIZx4yP3uIWJiwRVAXeAQ9BMPgL9iwL6B4psMrlnczcIJNrp5NtKSnkKX8S/Es59q5OIt+E2l2nU9fyuftygrJ90WZJvNhF4pAyNGBDO1mcezjF4uucT")
        data = b"BenchLM verification test\r\n"
        u.verify(data, signature)
        for content, sig in [(data+b"!", signature), (data, signature[::-1]), (data, b"")]:
            with self.assertRaises(ValueError):
                u.verify(content, sig)

    def test_opt_in_and_offline(self):
        with patch.object(u.threading, "Thread") as worker:
            self.manager.start()
            worker.assert_not_called()
            u.AIRLOCK.locked = True
            self.assertFalse(self.manager.request("enable")["auto"])
            self.manager.request("check")
            worker.assert_not_called()
            u.AIRLOCK.locked = False
            self.assertTrue(self.manager.request("enable")["auto"])
            worker.assert_called_once()
            self.manager.request("disable")
            self.assertTrue(self.manager.cancelled)
            self.assertFalse((self.home/"automatic-updates").exists())

    def test_rename_and_redirect_policy(self):
        from urllib.request import Request
        redirect = u.Redirect()
        req = Request(f"https://api.github.com/repos/{u.REPO}/releases/latest")
        self.assertEqual(redirect.redirect_request(req, None, 301, "", {}, u.LATEST).full_url, u.LATEST)
        for target in ("https://other.invalid/file", u.LATEST + "/other", u.LATEST.replace("https:", "http:")):
            with self.assertRaises(ValueError):
                redirect.redirect_request(req, None, 301, "", {}, target)
        u.AIRLOCK.locked = True
        with self.assertRaises(ValueError):
            redirect.redirect_request(req, None, 301, "", {}, u.LATEST)

    def test_repository_id_and_missing_asset(self):
        info = (b'{"tag_name":"v99.0.0","draft":false,"prerelease":false,'
                b'"html_url":"https://github.com/bryanbans/Renamed/releases/tag/v99.0.0"}')
        with (patch.object(u, "fetch", side_effect=[info, b"other", b"signature"]) as fetch,
              patch.object(u, "verify")):
            self.manager._check()
        self.assertEqual(fetch.call_args_list[0].args[0], u.LATEST)
        self.assertIn("/Renamed/releases/download/v99.0.0/", fetch.call_args_list[1].args[0])
        self.assertIn(u.RELEASES, self.manager.message)
        self.assertIsNone(self.manager.pending)

    def test_unreachable_and_bad_signature(self):
        with patch.object(u, "fetch", side_effect=u.URLError("offline")):
            self.manager._check()
        self.assertIn("Could not reach GitHub", self.manager.message)
        with patch.object(u, "fetch", side_effect=[
                b'{"tag_name":"v99.0.0","draft":false,"prerelease":false}', b"checksum", b"bad"]):
            self.manager._check()
        self.assertIn("signature", self.manager.message)
        self.assertIsNone(self.manager.pending)

    def test_changed_after_download(self):
        path = self.home/"installer.exe"
        path.write_bytes(b"changed")
        self.manager.pending = (path, hashlib.sha256(b"original").hexdigest(), "v9.0.0")
        with patch.object(u.subprocess, "Popen") as launch:
            with self.assertRaises(ValueError):
                self.manager.finish()
            launch.assert_not_called()
            self.manager.request("cancel")
            self.assertIsNone(self.manager.pending)
            self.assertEqual(path.read_bytes(), b"changed")

    def test_failed_install_pauses_and_cleans_cache(self):
        (self.home/"updates").mkdir()
        path = self.home/"updates/Vulcaris-99.0.0-windows-x64-setup.exe"
        path.write_bytes(b"fixture")
        record = self.home/"last-update.txt"
        record.write_text("v99.0.0 " + hashlib.sha256(b"fixture").hexdigest())
        self.manager.start()
        self.assertFalse(path.exists())
        self.assertEqual(self.manager.blocked, "v99.0.0")
        with patch.object(u, "fetch", return_value=b'{"tag_name":"v99.0.0","draft":false,"prerelease":false}') as fetch:
            self.manager._check()
            fetch.assert_called_once()
        with patch.object(u, "__version__", "99.0.0"):
            manager = u.Updates()
            manager.start()
            self.assertIsNone(manager.blocked)
            self.assertEqual(manager.message, "Updated to v99.0.0.")

    def test_unverified_release_never_staged(self):
        with patch.object(u, "fetch", side_effect=[
                b'{"tag_name":"v99.0.0","draft":false,"prerelease":false}', b"untrusted", b"bad"]):
            self.manager._check()
        self.assertIsNone(self.manager.pending)
        self.assertFalse(self.manager.busy)
        self.assertIn("Could not verify", self.manager.message)
