import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from benchlm.engine import BenchEngine
from benchlm.sandbox import verify_isolation_boundary
from benchlm.server import create_server
from tests.test_benchlm import _mock_hw


class MilestoneFourTests(unittest.TestCase):
    def setUp(self):
        self.engine = BenchEngine(hardware=_mock_hw(vram=16, ram_avail=32))
        self.server, _ = create_server(port=0, engine=self.engine)
        worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(worker.join, 2)
        self.addCleanup(self.server.shutdown)
        self.root = f"http://127.0.0.1:{self.server.server_port}"

    def request(self, path, body=None):
        req = Request(self.root + path, headers={"User-Agent": "Claude-Code private-agent"})
        if body is not None:
            req.data = json.dumps(body).encode()
        with urlopen(req, timeout=15) as response:
            return response.read()

    def test_api_metadata_dual_protocol_and_cancellation(self):
        private = "PRIVATE_SOURCE"
        request = {"model": "qwen2.5-coder-7b", "messages": [{"role": "user", "content": private}],
                   "stream": True, "tools": [{"name": "private-tool"}]}
        openai = (
            b'data: {"choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"id":"private-id"}]}}]}\n\n',
            b'data: {"choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"function":{"arguments":"private-arg"}}]}}]}\n\n',
            b'data: [DONE]\n\n',
        )
        anthropic = (
            b'event: content_block_start\ndata: {"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":"private-id"}}\n\n',
            b'event: message_stop\ndata: {"type":"message_stop"}\n\n',
        )
        with (
            patch.object(self.engine, "api_vram_free", return_value=8.25),
            patch.object(self.engine, "stream_chat_completions", side_effect=lambda _: iter_stream(openai)),
            patch.object(self.engine, "stream_anthropic_messages", side_effect=lambda _: iter_stream(anthropic)),
        ):
            self.request("/v1/chat/completions", request)
            self.request("/v1/messages", request)
            self.request("/v1/messages/count_tokens", request)
            closed = threading.Event()

            def cancelling_stream(_):
                try:
                    yield openai[0]
                finally:
                    closed.set()

            # Inject the socket write failure deterministically at the request handler.
            handler = self.server.RequestHandlerClass
            original = handler.end_headers

            def reset_client(instance):
                original(instance)
                if instance.path == "/v1/chat/completions":
                    instance.wfile.write = lambda _: (_ for _ in ()).throw(BrokenPipeError())

            with patch.object(handler, "end_headers", reset_client), \
                 patch.object(self.engine, "stream_chat_completions", side_effect=cancelling_stream):
                self.request("/v1/chat/completions", request)
            self.assertTrue(closed.is_set())
        ledger = json.loads(self.request("/api/activity"))
        self.assertEqual(ledger["outcomes"], {"ok": 3, "cancelled": 1})
        self.assertEqual(ledger["protocols"], {"anthropic": 2, "openai": 2})
        self.assertEqual(ledger["recent"][-1]["tool_calls"], 1)
        self.assertEqual(ledger["recent"][-2]["tool_calls"], 1)
        self.assertEqual(ledger["recent"][-1]["vram_free_gib"], 8.25)
        self.assertIsNotNone(ledger["recent"][-1]["ttft_ms"])
        self.assertEqual(ledger["recent"][-1]["client"], "Claude Code")
        self.assertTrue(ledger["recent"][1]["input_tokens_estimated"])
        for value in (private, "private-agent", "private-tool", "private-id", "private-arg"):
            self.assertNotIn(value, json.dumps(ledger))
        diagnostics = json.loads(self.request("/api/diagnostics"))["api_activity"]
        self.assertEqual(diagnostics["requests"], 4)
        self.assertNotIn("recent", diagnostics)
        self.assertEqual(json.loads(self.request("/api/activity/clear", {}))["requests"], 0)

    def test_multifile_validation_and_isolated_dry_run(self):
        draft = {
            "kind": "coding", "name": "Signal test", "prompt": "Correct the signal scale.",
            "starter_files": [
                {"name": "scale.py", "content": "def scale(value):\n    return value * 2\n"},
                {"name": "desk.py", "content": "from scale import scale\ndef lamp():\n    return scale(3)\n"},
            ],
            "editable_files": ["scale.py"],
            "assertions": ["desk.lamp() == 6", "desk.lamp() == 9"],
        }
        self.assertTrue(json.loads(self.request("/api/cases/validate", draft))["valid"])
        for invalid in ([], ["a.py", "b.py", "c.py", "d.py", "e.py"]):
            with self.assertRaises(HTTPError) as error:
                self.request("/api/cases/validate", {**draft, "editable_files": invalid})
            self.assertEqual(error.exception.code, 400)
        isolation = verify_isolation_boundary()
        if not isolation.available:
            self.skipTest(isolation.detail)
        result = json.loads(self.request("/api/cases/dry-run", draft))
        self.assertEqual(result["status"], "completed")
        self.assertFalse(result["passed"])
        self.assertEqual(result["checks"], {"desk.lamp() == 6": True, "desk.lamp() == 9": False})


def iter_stream(chunks):
    yield from chunks

