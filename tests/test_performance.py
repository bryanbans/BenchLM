"""Correctness gates for optimizations. Timing is reported by vulcaris.perf."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from vulcaris import gguf, spaces
from vulcaris.projects import Projects
from tests.test_projects import Engine


class PerformanceTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.engine = Engine()
        self.legacy = self.root / "projects.json"
        self.legacy.write_text(json.dumps({
            "projects": {}, "queue": [],
            "threads": {"a": {"title": "Gate", "project": "", "updated": 1, "archived": False,
                              "pinned": False, "messages": [{"text": 'Check "Étoile" 42%', "role": "assistant",
                                                             "status": "done"}]}}}), encoding="utf8")
        self.ws = Projects(self.engine, self.root)

    def test_import_once_search_and_delete(self):
        before = self.legacy.read_bytes()
        for query in ['"étoi', "42", "%", "GAT", "42%"]:
            self.assertEqual(self.ws.api(dict(action="search", query=query))["matches"], ["a"])
        self.ws.api(dict(action="rename", thread="a", title="Orbit"))
        restored = Projects(self.engine, self.root)
        self.assertEqual(restored.store.search("gate"), [])
        self.assertEqual(restored.store.search("orbit"), ["a"])
        restored.api(dict(action="delete", thread="a"))
        self.assertEqual(restored.store.search("orbit"), [])
        self.assertEqual(Projects(self.engine, self.root).data["threads"], {})
        self.assertEqual(before, self.legacy.read_bytes())

    def test_compact_delta_cursor_and_restart(self):
        first = self.ws.api(dict(action="state", compact=True))
        self.assertTrue(first["threads"]["a"]["deferred"])
        self.assertIn("42%", self.ws.api(dict(action="history", thread="a"))[0]["text"])
        req = dict(action="state", since=first["version"])
        self.assertTrue(self.ws.api(req)["unchanged"])
        key = self.ws.api(dict(action="new"))["thread"]
        self.ws.api(dict(action="delete", thread="a"))
        delta = self.ws.api(req)
        self.assertEqual(list(delta["threads"]), [key])
        self.assertEqual(delta["removed"], ["a"])
        self.assertNotIn("delta", Projects(self.engine, self.root).api(req))

    def test_wait_releases_lock_and_wakes(self):
        cursor = self.ws.api(dict(action="state"))["version"]
        out = []
        thread = Thread(target=lambda: out.append(self.ws.api(dict(action="state", since=cursor, wait=True))))
        thread.start()
        self.ws.api(dict(action="pinned", thread="a"))
        thread.join(2)
        self.assertTrue(out[0]["threads"]["a"]["pinned"])

    def test_transaction_rollback_preserves_index_and_memory(self):
        with patch("vulcaris.project_store.searchable", side_effect=ValueError("fault")):
            with self.assertRaises(ValueError):
                self.ws.api(dict(action="rename", thread="a", title="Broken"))
        self.assertEqual(self.ws.data["threads"]["a"]["title"], "Gate")
        self.assertEqual(Projects(self.engine, self.root).store.search("gate"), ["a"])

    def test_header_cache_invalidates_on_replacement(self):
        path = self.root / "test.gguf"
        path.write_bytes(b"data")
        with patch.object(gguf, "inspect_gguf", return_value={}) as inspect:
            gguf.scan_local_ggufs(self.root)
            gguf.scan_local_ggufs(self.root)
            self.assertEqual(inspect.call_count, 1)
            path.write_bytes(b"new data")
            gguf.scan_local_ggufs(self.root)
            self.assertEqual(inspect.call_count, 2)

    def test_index_matches_uncached_and_handles_removal(self):
        path = self.root / "demo.bm25"
        sources = [dict(name="jobs.pdf", pages=["work " * 400, "crew standby " * 300])]
        (self.root / "demo.json").write_text(json.dumps(dict(sources=sources)), encoding="utf8")
        def query(index):
            return spaces.retrieve_relevant_pages(sources, "crew standby", token_budget=600, index_path=index)
        expected = query(None)
        self.assertEqual(expected, query(path))
        with patch.object(spaces, "_tokenize", wraps=spaces._tokenize) as tokens:
            self.assertEqual(expected, query(path))
            self.assertEqual(tokens.call_count, 1)
        path.write_bytes(b"bad index")
        self.assertEqual(expected, query(path))
        spaces.remove_source_from_space("demo", "jobs.pdf", self.root)
        self.assertFalse(path.exists())
        self.assertEqual(expected, query(path))
        self.assertFalse(path.exists())
