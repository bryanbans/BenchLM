import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from benchlm.engine import BenchEngine
from benchlm.sandbox import verify_isolation_boundary
from benchlm.server import create_server
from benchlm.terminal import LocalAPI, Workspace
from benchlm.verify_tools import _headers, _read_anthropic_sse, verify_external_coding_workflows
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
        req = Request(self.root + path, headers={"User-Agent": "claude-cli/2.1.337 private-agent"})
        if body is not None:
            req.data = json.dumps(body).encode()
        with urlopen(req, timeout=15) as response:
            return response.read()

    def test_terminal_chat_tracks_stream_and_filters_control_sequences(self):
        workspace = Workspace(LocalAPI(self.server.server_port), attached=True, color=False)
        workspace.data["status"] = {
            "backend_mode": "llama-server", "lifecycle": "ready", "active_model": {"id": "test-model"},
        }
        chunks = iter([b'data: {"choices":[{"delta":{"content":"Pass"}}]}\n\n',
                       b'data: [DONE]\n\n'])
        with patch.object(self.engine, "stream_chat_completions", return_value=chunks):
            self.assertTrue(workspace._chat("Test prompt"))
            for _ in range(20):
                workspace.drain()
                if workspace.history:
                    break
                threading.Event().wait(0.1)
        self.assertEqual(workspace.history[-1]["content"], "Pass")
        workspace.history[-1]["content"] += "\x1b[2J"
        self.assertNotIn("\x1b", workspace.render(64, 19))
        self.assertEqual(json.loads(self.request("/api/activity"))["recent"][0]["client"], "BenchLM Terminal")

    def test_terminal_attached_session_cannot_reconfigure_engine(self):
        workspace = Workspace(LocalAPI(self.server.server_port), attached=True, color=False)
        with patch.object(workspace.api, "json") as request:
            self.assertTrue(workspace.command("/start qwen2.5-coder-7b"))
            self.assertTrue(workspace.command("/offline off"))
            request.assert_not_called()
        self.assertIn("shared", workspace.notice)
        workspace.handle("tab")
        self.assertEqual(workspace.view, 2)
        self.assertIn("[Activity]", workspace.render(42, 14))

    def test_responses_native_stream_and_input_tokens(self):
        requests = []
        item = {"type": "response.output_item.added", "output_index": 0,
                "item": {"type": "function_call", "name": "private-tool"}}
        done = {"type": "response.completed", "response": {"usage": {"input_tokens": 32}}}
        events = b"".join(
            f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode()
            for event in (item, done)
        )

        class NativeResponses(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append((self.path, body, self.headers.get("Authorization")))
                stream = self.path == "/v1/responses"
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream" if stream else "application/json")
                self.end_headers()
                self.wfile.write(events if stream else b'{"input_tokens": 32}')

        upstream = ThreadingHTTPServer(("127.0.0.1", 0), NativeResponses)
        worker = threading.Thread(target=upstream.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(upstream.server_close)
        self.addCleanup(worker.join, 2)
        self.addCleanup(upstream.shutdown)
        self.engine.state.backend_mode = "llama-server"
        self.engine.state.lifecycle = "ready"
        self.engine.state.upstream_url = f"http://127.0.0.1:{upstream.server_port}"
        payload = {"stream": True, "store": True, "input": "private-input"}
        with patch.object(self.engine, "_ensure_loaded"):
            for path in ("/v1/responses", "/v1/responses/input_tokens"):
                request = Request(self.root + path, data=json.dumps(payload).encode(),
                                  headers={"User-Agent": "codex_exec/0.174.0", "Authorization": "Bearer private-key"})
                with urlopen(request, timeout=15) as response:
                    data = response.read()
                    if path == "/v1/responses":
                        self.assertEqual(response.headers.get_content_type(), "text/event-stream")
                        self.assertEqual(data, events)
                    else:
                        self.assertEqual(json.loads(data), {"input_tokens": 32})

        self.assertEqual(requests, [
            ("/v1/responses", {**payload, "store": False}, None),
            ("/v1/responses/input_tokens", payload, None),
        ])
        ledger = json.loads(self.request("/api/activity"))
        self.assertEqual(ledger["protocols"], {"responses": 2})
        streamed = next(row for row in ledger["recent"] if row["stream"])
        self.assertEqual(streamed["outcome"], "ok")
        self.assertEqual(streamed["client"], "Codex CLI")
        self.assertEqual(streamed["tool_calls"], 1)
        self.assertEqual(streamed["input_tokens"], 32)
        for private in ("private-tool", "private-input", "private-key"):
            self.assertNotIn(private, json.dumps(ledger))

    def test_responses_requires_native_engine(self):
        with patch.object(self.engine, "_ensure_loaded"):
            with self.assertRaises(HTTPError) as error:
                self.request("/v1/responses", {"input": "Hello", "stream": True})
        with error.exception as response:
            self.assertEqual(response.code, 503)
            self.assertIn("Start a local model", json.load(response)["error"]["message"])

    def test_anthropic_standalone_tool_call_and_result(self):
        url = self.root + "/v1/messages"
        payload = {
            "messages": [{"role": "user", "content": "Run the tests."}],
            "tools": [{"name": "run_pytest"}],
            "tool_choice": {"type": "auto"},
            "thinking": {"type": "disabled"},
        }
        tool_json = json.dumps({"name": "run_pytest", "arguments": {"target": "test_discount.py"}})

        def chunks(*deltas, finish_reason="stop"):
            for delta in deltas:
                yield f"data: {json.dumps({'choices': [{'delta': delta}]})}\n\n".encode()
            yield f"data: {json.dumps({'choices': [{'finish_reason': finish_reason}]})}\n\n".encode()

        with patch.object(self.engine, "stream_chat_completions", return_value=chunks(
            {"content": "`"}, {"content": "``json\n"}, {"content": tool_json}, {"content": "\n```"},
        )) as upstream:
            first = _read_anthropic_sse(url, payload, _headers(anthropic=True))
        self.assertEqual(first["text"], "")
        self.assertEqual(first["stop_reason"], "tool_use")
        self.assertIn("message_stop", first["events"])
        self.assertEqual(len(first["tool_uses"]), 1)
        tool = first["tool_uses"][0]
        self.assertEqual(tool["input"], {"target": "test_discount.py"})
        forwarded = upstream.call_args.args[0]
        self.assertEqual(forwarded["chat_template_kwargs"], {"enable_thinking": False})
        self.assertEqual(forwarded["tool_choice"], "auto")

        follow_up = {"messages": [
            *payload["messages"],
            {"role": "assistant", "content": [{"type": "tool_use", **tool}]},
            {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool["id"], "content": [{"type": "text", "text": "3 passed"}]},
                {"type": "text", "text": "Report the exact count."},
            ]},
        ]}
        with patch.object(self.engine, "stream_chat_completions", return_value=chunks(
            {"content": "3 passed."},
        )) as upstream:
            second = _read_anthropic_sse(url, follow_up, _headers(anthropic=True))
        self.assertEqual(second["stop_reason"], "end_turn")
        self.assertEqual(second["text"], "3 passed.")
        messages = upstream.call_args.args[0]["messages"]
        self.assertEqual(messages[-3]["tool_calls"][0]["id"], tool["id"])
        self.assertEqual(messages[-2], {"role": "tool", "tool_call_id": tool["id"], "content": "3 passed"})
        self.assertEqual(messages[-1]["content"], "Report the exact count.")

    def test_anthropic_reports_truncated_tool_call(self):
        payload = {"messages": [], "tools": [{"name": "run_pytest"}]}
        chunks = [
            {"delta": {"tool_calls": [
                {"index": 0, "id": "call_1", "function": {"name": "run_pytest", "arguments": '{"target"'}},
            ]}},
            {"finish_reason": "length"},
        ]
        stream = (f"data: {json.dumps({'choices': [chunk]})}\n\n".encode() for chunk in chunks)
        with patch.object(self.engine, "stream_chat_completions", return_value=stream):
            result = _read_anthropic_sse(self.root + "/v1/messages", payload, _headers(anthropic=True))
        self.assertEqual(result["stop_reason"], "max_tokens")
        self.assertIsNone(result["tool_uses"][0]["input"])

        text = '<tool_call>{"name":"run_pytest","arguments":{}}</tool_call>'
        chunks[0] = {"delta": {"content": text}}
        stream = (f"data: {json.dumps({'choices': [chunk]})}\n\n".encode() for chunk in chunks)
        with patch.object(self.engine, "stream_chat_completions", return_value=stream):
            result = _read_anthropic_sse(self.root + "/v1/messages", payload, _headers(anthropic=True))
        self.assertEqual(result["stop_reason"], "max_tokens")
        self.assertEqual(result["text"], text)
        self.assertEqual(result["tool_uses"], [])

        response = {"choices": [{"finish_reason": "length", "message": {"content": ""}}]}
        with patch.object(self.engine, "chat_completions", return_value=response):
            result = json.loads(self.request("/v1/messages", payload))
        self.assertEqual(result["stop_reason"], "max_tokens")

    def test_tool_check_stops_after_invalid_anthropic_call(self):
        openai = {"choices": [{"message": {"content": "No tool used"}}]}
        first = {
            "events": ["message_start", "message_stop"], "stop_reason": "max_tokens",
            "tool_uses": [{"id": "call_1", "name": "run_pytest", "input": None}], "ttft_ms": 10,
        }
        with (
            patch("benchlm.verify_tools._post_json", side_effect=[openai, {"input_tokens": 10}]),
            patch("benchlm.verify_tools._read_anthropic_sse", return_value=first) as read,
            patch("benchlm.verify_tools.verify_isolation_boundary") as isolation,
        ):
            isolation.return_value.available = False
            report = verify_external_coding_workflows(self.root, roundtrips_only=True)
        read.assert_called_once()
        self.assertFalse(report["checks"][1]["passed"])
        self.assertEqual(report["checks"][1]["turn1_stop_reason"], "max_tokens")
        self.assertIsNone(report["checks"][1]["turn2_stop_reason"])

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

