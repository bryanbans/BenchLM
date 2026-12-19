import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vulcaris.airlock import AIRLOCK
from vulcaris.memory import memories
from vulcaris.server import create_server
from tests.test_projects import Engine


class MemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.addCleanup(AIRLOCK.set_ephemeral_mode, AIRLOCK.ephemeral_mode)
        AIRLOCK.set_ephemeral_mode(False)

    def call(self, action, scope="personal", **args):
        return memories(self.home, scope, dict(action=action, **args))["items"]

    def test_consent_is_revision_and_scope_specific(self):
        self.assertFalse(self.call("list"))
        self.assertFalse(list(self.home.iterdir()))
        key = self.call("create", text="Use UTC", days=30)[0]["id"]
        with self.assertRaises(ValueError):
            self.call("recall", ids=[key])
        self.call("approve", id=key)
        self.assertEqual(self.call("recall", ids=[key])[0]["text"], "Use UTC")
        for scope in ("workspace:a", "workspace:b", "project:a"):
            self.assertFalse(self.call("list", scope))
            with self.assertRaises(ValueError):
                self.call("recall", scope, ids=[key])
            with self.assertRaises(ValueError):
                self.call("delete", scope, id=key)
        revised = self.call("edit", id=key, text="Use EST", days=7)[0]
        self.assertFalse(revised["approved"])
        self.assertNotEqual(key, revised["id"])
        with self.assertRaises(ValueError):
            self.call("recall", ids=[key])
        self.assertFalse(self.call("reject", id=revised["id"]))

    def test_retention_and_limits(self):
        with patch("vulcaris.memory.time.time", return_value=0):
            key = self.call("create", text="expires", days=1)[0]["id"]
            self.call("approve", id=key)
            keep = self.call("create", text="keep", days=0)[0]["id"]
        self.assertEqual([r["id"] for r in self.call("list")], [keep])
        self.assertFalse(self.call("delete", id=keep))
        for text, days in [(" ", 7), ("x"*401, 7), ("note", -1), ("note", True)]:
            with self.assertRaises(ValueError):
                self.call("create", text=text, days=days)
        for ids in ([], [keep]*5, "bad"):
            with self.assertRaises(ValueError):
                self.call("recall", ids=ids)

    def test_private_denies_reads_and_writes(self):
        AIRLOCK.set_ephemeral_mode(True)
        for action in ("list", "create", "recall", "approve", "edit", "delete", "clear"):
            with self.assertRaisesRegex(ValueError, "Private"):
                self.call(action, text="test", days=7)
        self.assertFalse(list(self.home.iterdir()))

    def test_loopback_api(self):
        with patch.dict(os.environ, VULCARIS_HOME=str(self.home)):
            server, _ = create_server(port=0, engine=Engine())
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            base = "http://127.0.0.1:" + str(server.server_port)

            def post(origin, scope="personal"):
                data = json.dumps(dict(scope=scope, action="list")).encode()
                headers = {"Content-Type": "application/json", "Origin": origin}
                with urlopen(Request(base + "/api/memory", data, headers), timeout=4) as response:
                    self.assertEqual(response.headers["Cache-Control"], "no-store")
                    return json.load(response)

            self.assertEqual(post(base), {"items": []})
            for origin, scope, expected in [("https://example.org", "personal", 403),
                                            (base, "workspace:missing", 400),
                                            (base, "project:missing", 400), (base, "all", 400)]:
                with self.assertRaises(HTTPError) as context:
                    post(origin, scope)
                self.assertEqual(context.exception.code, expected)
            AIRLOCK.set_ephemeral_mode(True)
            with self.assertRaises(HTTPError):
                post(base)
