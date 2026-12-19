"""Studio access policy on a disposable local HTTP listener."""
from http.client import HTTPConnection
from pathlib import Path
import tempfile
import threading
import unittest

from tests.test_benchlm import _mock_hw
from vulcaris.engine import BenchEngine
from vulcaris.server import create_server, _create_handler
from vulcaris.storage import BenchConfig


class StudioAccessTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        engine = BenchEngine(hardware=_mock_hw(4, 10), config=BenchConfig(models_dir=folder.name))
        self.server, self.engine = create_server(port=0, engine=engine, chats_root=root / "chats",
                                                 spaces_root=root / "spaces")
        self.addCleanup(self.server.server_close)
        self.port = self.server.server_port
        self.origin = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)

    def request(self, path, method="GET", **headers):
        client = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            client.request(method, path, headers=headers)
            response = client.getresponse()
            response.read()
            return response.status, response.getheader("Access-Control-Allow-Origin")
        finally:
            client.close()

    def test_public_and_local(self):
        for path in ("/", "/projects", "/documents.js", "/api/health", "/api/chats", "/api/config"):
            self.assertEqual(self.request(path, Origin=self.origin)[0], 200, path)
        self.assertEqual(self.request("/api/chats")[0], 200)
        for host in ("localhost", "[::1]"):
            authority = f"{host}:{self.port}"
            self.assertEqual(self.request("/api/chats", Host=authority, Origin="http://" + authority),
                             (200, "http://" + authority))

    def test_private_routes(self):
        for origin in ("http://localhost.invalid", "http://localhost:9999", "null"):
            for path in ("/api/chats", "/api/chats/missing", "/api/spaces", "/api/config",
                         "/api/status", "/api/models", "/api/feedback", "/api/diagnostics", "/api/requests"):
                status, allowed = self.request(path, Origin=origin)
                self.assertEqual(status, 403, path)
                self.assertNotEqual(allowed, origin)
        self.assertEqual(self.request("/api/config", **{"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.request("/api/chats", "POST", Origin="null")[0], 403)

    def test_authority_for_all_methods(self):
        for method in ("GET", "POST", "DELETE", "OPTIONS"):
            for path in ("/", "/api/health", "/api/chats", "/v1/models"):
                self.assertEqual(self.request(path, method, Host=f"other.invalid:{self.port}")[0], 403)

    def test_network_policy_on_local_listener(self):
        # Exercise network binding policy without exposing a test port on the LAN.
        self.engine.config.api_key = "test-key"
        self.server.RequestHandlerClass = _create_handler(self.engine, "0.0.0.0", self.port)
        for path in ("/api/config", "/api/chats", "/api/diagnostics", "/v1/models"):
            self.assertEqual(self.request(path)[0], 401)
        self.assertEqual(self.request("/api/config", Authorization="Bearer test-key")[0], 200)
        self.assertEqual(self.request("/v1/models", Authorization="Bearer test-key")[0], 200)
