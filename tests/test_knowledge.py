import array
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vulcaris.airlock import AIRLOCK
from vulcaris.knowledge import Knowledge
from vulcaris.server import create_server
from vulcaris.spaces import create_or_update_space
from tests.test_projects import Engine


class TestEncoder:
    """Deterministic semantic fixture, no network, model or native engine required."""
    path = Path(__file__)

    def encode(self, texts, query=False):
        return [array.array("f", [1, 0] if "vacation" in t or "leave" in t else [0, 1])
                for t in texts]

    def release(self, closing=False):
        pass


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.docs = self.root / "records"
        self.docs.mkdir()
        self.spaces = self.root / "home" / "spaces"
        self.sid = create_or_update_space(name="Records", base_dir=self.spaces)["id"]
        self.other = create_or_update_space(name="Other", base_dir=self.spaces)["id"]
        self.addCleanup(AIRLOCK.set_ephemeral_mode, AIRLOCK.ephemeral_mode)
        AIRLOCK.set_ephemeral_mode(False)
        self.start()

    def start(self):
        self.library = Knowledge(self.spaces, TestEncoder(), interval=.1)
        self.addCleanup(self.library.close)

    def call(self, action, **fields):
        return self.library.api({"space_id": self.sid, "action": action, **fields})

    def wait(self, condition):
        for _ in range(150):
            state = self.call("status")
            if condition(state):
                return state
            time.sleep(.05)
        self.fail(str(state))

    def link(self):
        self.call("link", path=str(self.docs))
        self.wait(lambda s: s["checked"])

    def search(self, q):
        return self.call("search", query=q)["hits"]

    def test_hybrid_scope_and_persistence(self):
        (self.docs / "staff.md").write_text("Twenty days of annual leave")
        (self.docs / "ledger.txt").write_text("Reference AR-4912")
        self.link()
        self.assertEqual(self.search("vacation"), [])
        self.call("enable")
        self.wait(lambda s: s["embedded"] == 2)
        self.assertEqual(self.search("vacation")[0]["name"], "staff.md")
        self.assertEqual(self.search("AR-4912")[0]["name"], "ledger.txt")
        self.assertFalse(self.call("status", space_id=self.other)["linked"])
        with self.assertRaises(ValueError):
            self.call("search", space_id=self.other, query="leave")
        self.library.close()
        self.start()
        self.assertEqual(self.search("vacation")[0]["match"], "Semantic")
        self.call("disable")
        self.assertEqual(self.call("status")["embedded"], 0)
        self.assertFalse(self.search("vacation"))

    def test_watch_and_stale_references(self):
        path = self.docs / "policy.md"
        self.link()
        self.call("enable")
        path.write_text("annual leave")
        self.wait(lambda s: s["embedded"] == 1)
        ref = self.search("vacation")[0]["ref"]
        self.assertEqual(self.call("inspect", ref=ref)["body"], "annual leave")
        path.write_text("Updated policy")
        with self.assertRaises(ValueError):
            self.call("inspect", ref=ref)
        self.wait(lambda s: s["embedded"] and any(r["body"] == "Updated policy" for r in self.search("updated")))
        self.assertFalse(self.search("vacation"))
        renamed = path.rename(self.docs / "renamed.md")
        self.wait(lambda s: s["embedded"] and any(r["name"] == renamed.name for r in self.search("policy")))
        renamed.unlink()
        self.assertEqual(self.search("policy"), [])
        self.wait(lambda s: s["files"] == s["chunks"] == s["embedded"] == 0)
        with self.library.lock, self.library.database(self.sid) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM terms").fetchone()[0], 0)

    def test_pause_private_and_disconnect(self):
        path = self.docs / "index.txt"
        path.write_text("telescope")
        self.link()
        self.call("pause")
        with self.assertRaises(ValueError):
            self.search("telescope")
        self.call("resume")
        AIRLOCK.set_ephemeral_mode(True)
        for action in ["status", "search", "inspect", "link", "install", "sync"]:
            with self.assertRaisesRegex(ValueError, "Private"):
                self.call(action)
        AIRLOCK.set_ephemeral_mode(False)
        self.assertFalse(self.call("unlink")["linked"])
        self.assertEqual(path.read_text(), "telescope")
        self.assertFalse(list(self.library.folder.glob("*.sqlite3")))

    def test_nested_sources_exclusions_and_page_numbers(self):
        for name in ("a", "b"):
            folder = self.docs / name
            folder.mkdir()
            (folder / "costs.txt").write_text("report\n"*1000 + "xenon")
        (self.docs / ".private.md").write_text("secret")
        (self.docs / "bad.pdf").write_bytes(b"")
        (self.docs / "ignore.bin").write_text("xenon")
        self.link()
        self.assertEqual(self.call("status")["issues"], 1)
        hits = self.search("xenon")
        self.assertEqual({r["name"] for r in hits}, {"a/costs.txt", "b/costs.txt"})
        self.assertTrue(all(r["page"] > 1 for r in hits))
        self.assertFalse(self.search("secret"))
        with self.assertRaises(ValueError):
            self.call("link", space_id=self.other, path=str(self.spaces))

    def test_unchanged_files_not_reparsed_and_failure_fallback(self):
        (self.docs / "data.csv").write_text("code,price\nQW-120,30")
        self.link()
        with patch("vulcaris.knowledge.extract") as extract:
            self.call("sync")
            self.wait(lambda s: s["status"] == "Up to date")
            extract.assert_not_called()
        with patch.object(self.library.encoder, "encode", side_effect=ValueError):
            self.call("enable")
            data = self.call("search", query="QW-120")
            self.assertTrue(data["warning"])
            self.assertEqual(data["hits"][0]["match"], "Keyword")

    def test_http_origin_and_space_cleanup(self):
        with patch.dict(os.environ, VULCARIS_HOME=str(self.root / "home")):
            server, _ = create_server(port=0, engine=Engine(), spaces_root=self.spaces)
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = "http://127.0.0.1:" + str(server.server_port)
            body = json.dumps(dict(space_id=self.sid, action="link", path=str(self.docs))).encode()
            for origin in ("https://example.com", url):
                req = Request(url + "/api/knowledge", body, {"Origin": origin, "Content-Type": "application/json"})
                if origin != url:
                    with self.assertRaises(HTTPError) as err:
                        urlopen(req)
                    self.assertEqual(err.exception.code, 403)
                else:
                    with urlopen(req) as response:
                        self.assertTrue(json.load(response)["linked"])
            with urlopen(Request(url + "/api/spaces/" + self.sid, method="DELETE", headers={"Origin":url})) as response:
                self.assertTrue(json.load(response)["deleted"])
            self.assertFalse(list(self.library.folder.glob("*.sqlite3")))
