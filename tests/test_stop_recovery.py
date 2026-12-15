"""Deterministic offline checks for Stop: upstream release, next request, and stored partial replies."""
import json
import select
import shutil
import subprocess
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen

from benchlm.engine import BenchEngine
from benchlm.server import create_server
from tests.test_benchlm import _mock_hw

UI = Path(__file__).resolve().parents[1] / "benchlm" / "ui"
CHUNK = b'data: {"choices":[{"index":0,"delta":{"content":"word "}}]}\n\n'
DONE = b'data: {"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n'


class StopReleasesUpstream(unittest.TestCase):
    def setUp(self):
        released, served = threading.Event(), []

        class Upstream(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if body["messages"][-1]["content"] == "prefill":
                    # Like llama.cpp while it ingests the prompt: no header or token yet, but a closed
                    # client connection is noticed and the work is dropped.
                    deadline = time.monotonic() + 4
                    while time.monotonic() < deadline:
                        if select.select([self.connection], [], [], 0.02)[0] and not self.connection.recv(1, 2):
                            released.set()
                            return
                    served.append("prefill finished")
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                try:
                    if body["messages"][-1]["content"] == "short":
                        self.wfile.write(CHUNK + DONE)
                        served.append("short")
                        return
                    for _ in range(400):  # a long generation that only a disconnect can end
                        self.wfile.write(CHUNK)
                        self.wfile.flush()
                        time.sleep(0.02)
                except (ConnectionError, OSError):
                    released.set()

        upstream = ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
        self.released, self.served = released, served
        self.engine = BenchEngine(hardware=_mock_hw(vram=16, ram_avail=32))
        self.engine.state.backend_mode = "llama-server"
        self.engine.state.lifecycle = "ready"
        self.engine.state.upstream_url = f"http://127.0.0.1:{upstream.server_port}"
        self.server, _ = create_server(port=0, engine=self.engine)
        self.root = f"http://127.0.0.1:{self.server.server_port}"
        for srv in (upstream, self.server):
            worker = threading.Thread(target=srv.serve_forever, daemon=True)
            worker.start()
            self.addCleanup(worker.join, 2)
            self.addCleanup(srv.server_close)
            self.addCleanup(srv.shutdown)

    def post(self, text):
        body = json.dumps({"model": "m", "stream": True, "messages": [{"role": "user", "content": text}]}).encode()
        return urlopen(Request(self.root + "/v1/chat/completions", data=body), timeout=15)

    def test_stop_during_prompt_ingestion_drops_upstream_work_promptly(self):
        with patch.object(self.engine, "_ensure_loaded"):
            response = self.post("prefill")  # Studio already shows the Stop button here
            time.sleep(0.2)
            started = time.monotonic()
            response.close()
            self.assertTrue(self.released.wait(2), "upstream kept ingesting after the client left")
            self.assertLess(time.monotonic() - started, 1.5)
            with self.post("short") as again:
                self.assertIn(b"[DONE]", again.read())
        self.assertEqual(self.served, ["short"])

    def test_client_stop_releases_upstream_and_next_request_succeeds(self):
        with patch.object(self.engine, "_ensure_loaded"):
            response = self.post("long")
            self.assertTrue(response.readline().startswith(b"data:"))
            response.close()  # what the browser's AbortController does
            self.assertTrue(self.released.wait(5), "upstream stream was not released after the client left")
            with self.post("short") as again:
                self.assertIn(b"[DONE]", again.read())
        self.assertEqual(self.served, ["short"])
        deadline, outcomes = time.monotonic() + 5, {}
        while time.monotonic() < deadline:
            outcomes = json.loads(urlopen(self.root + "/api/activity", timeout=5).read())["outcomes"]
            if outcomes.get("cancelled") and outcomes.get("ok"):
                break
            time.sleep(0.05)
        self.assertEqual(outcomes, {"cancelled": 1, "ok": 1})

    def test_abandoned_upstream_read_exception_is_recorded_as_cancelled(self):
        from benchlm.telemetry import current_request

        def interrupted(_payload):
            current_request.get().abandon()
            raise OSError("upstream closed during read")
            yield  # generator, like the engine stream

        with patch.object(self.engine, "stream_chat_completions", side_effect=interrupted):
            with self.post("long") as response:
                response.read()
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            outcomes = json.loads(urlopen(self.root + "/api/activity", timeout=5).read())["outcomes"]
            if outcomes:
                break
            time.sleep(0.05)
        self.assertEqual(outcomes, {"cancelled": 1})


@unittest.skipUnless(shutil.which("node"), "Requires Node for browser logic")
class StoppedReplyHistory(unittest.TestCase):
    def run_js(self, script):
        source = (UI / "documents.js").read_text(encoding="utf8")
        start = source.index("// A reply the user stopped")
        end = source.index("async function exportMarkdown")
        code = "const assert = require('node:assert/strict');\n" + source[start:end] + script
        subprocess.run(["node", "-"], input=code.encode(), check=True, timeout=10)

    def test_partial_and_empty_replies_tell_the_model_they_were_cut_short(self):
        self.run_js("""
const partial = modelMessage({role:'assistant', content:'The first two', stopped:true});
assert.equal(partial.content, 'The first two\\n\\n[Reply stopped by user before it finished.]');
assert.equal(modelMessage({role:'assistant', content:'', stopped:true}).content,
  '[Reply stopped by user before any text appeared.]');
assert.equal(modelMessage({role:'assistant', content:'Done.'}).content, 'Done.');
assert.equal(modelMessage({role:'assistant', content:'x', stopped:true, sources:[{name:'a', pages:['t']}]}).content[0].text.includes('stopped by user'), true);
""")

    def test_studio_stores_stop_as_flag_not_as_model_text(self):
        html = (UI / "index.html").read_text(encoding="utf8")
        # The display note must never be appended to the stored accumulator.
        self.assertNotRegex(html, r"acc\s*\+=\s*['\"]\\n\\n\*\(Generation stopped")
        self.assertIn("stopped = err.name === 'AbortError'", html)
        self.assertIn("...(stopped ? {stopped: true} : {})", html)
        # Reloading a saved stopped reply shows the note again.
        self.assertRegex(html, r"m\.stopped && m\.answerMode !== 'Strict' \? m\.content \+ STOPPED_NOTE_MD")


if __name__ == "__main__":
    unittest.main()
