"""Generated connection settings respect the current loopback port and credentials."""
import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from vulcaris.engine import BenchEngine, build_integration_snippets
from vulcaris.server import create_server
from vulcaris.storage import BenchConfig
from tests.test_benchlm import _mock_hw


class IntegrationCenterTests(unittest.TestCase):
    def test_current_and_legacy_client_settings(self):
        model = "test-model"
        root = "http://127.0.0.1:1337/v1"
        snippets = build_integration_snippets(1337, model)
        self.assertIn(root + "/chat/completions", snippets["VS Code (Custom Endpoint)"])
        self.assertIn("schema: v1", snippets["Continue (YAML)"])
        for name in ("Continue (YAML)", "Open WebUI", "Codex CLI (OpenAI Responses)"):
            self.assertIn(root, snippets[name])
        self.assertIn("http://127.0.0.1:1337", snippets["Claude Code (Anthropic API)"])
        legacy = json.loads(snippets["OpenCode 1"])
        self.assertEqual(legacy["provider"]["vulcaris"]["options"]["baseURL"], root)
        self.assertEqual(legacy["permission"], "deny")
        current = json.loads(snippets["OpenCode 2"])
        self.assertEqual(current["providers"]["vulcaris"]["settings"]["baseURL"], root)
        self.assertEqual(current["model"], "vulcaris/" + model)
        self.assertIn(model, current["providers"]["vulcaris"]["models"])

    def test_api_returns_placeholder_and_actual_server_port(self):
        with tempfile.TemporaryDirectory() as temp:
            engine = BenchEngine(hardware=_mock_hw(8, 16), config=BenchConfig(models_dir=temp, api_key="private-test-key"))
            server, _ = create_server(port=0, engine=engine, spaces_root=Path(temp) / "spaces")
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                root = f"http://127.0.0.1:{server.server_port}"
                with urllib.request.urlopen(root + "/api/integrations?model_id=test-model") as response:
                    data = json.load(response)
                self.assertEqual(data["base_url"], root + "/v1")
                self.assertTrue(data["requires_api_key"])
                self.assertIn("YOUR_VULCARIS_API_KEY", data["snippets"]["Continue (YAML)"])
                self.assertNotIn("private-test-key", json.dumps(data))
            finally:
                server.shutdown()
                server.server_close()
