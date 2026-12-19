import json
import tempfile
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vulcaris.mcp_connector import Connector, connector_action, connector_endpoint
from vulcaris.mcp_folder import create_folder_server
from vulcaris.server import create_server


@contextmanager
def running(server):
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


class TestMcpConnector(unittest.TestCase):
    def test_folder_round_trip_and_private_space_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shared = root / "shared"
            shared.mkdir()
            (shared / "Manual.txt").write_text("The superintendent checks access.", encoding="utf-8")
            (shared / ".secret.txt").write_text("hidden", encoding="utf-8")
            (root / "outside.txt").write_text("unshared", encoding="utf-8")
            folder_server, endpoint = create_folder_server(str(shared))
            app, _ = create_server(port=0, spaces_root=root / "spaces", chats_root=root / "chats")
            base = f"http://127.0.0.1:{app.server_port}"

            def post(path, body, **headers):
                request = Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
                with urlopen(request, timeout=10) as reply:
                    return json.load(reply)

            with running(folder_server), running(app):
                space = post("/api/spaces", {"name": "Construction"})
                scope = {"space_id": space["id"]}
                api = "/api/spaces/mcp/"
                with self.assertRaises(HTTPError) as blocked:
                    post(api + "save", {**scope, "endpoint": endpoint}, Origin="http://example.invalid")
                self.assertEqual(blocked.exception.code, 403)
                self.assertEqual(post(api + "save", {**scope, "endpoint": endpoint})["mcp_endpoint"], endpoint)
                entries = post(api + "browse", scope)["resources"]
                self.assertEqual([entry["name"] for entry in entries], ["Manual.txt"])
                self.assertTrue(entries[0]["uri"].startswith("vulcaris-folder:///"))
                with Connector(endpoint) as legacy:
                    old = legacy.request("resources/read", {"uri": "benchlm-folder:///Manual.txt"})
                    self.assertEqual(old["contents"][0]["text"], "The superintendent checks access.")
                result = post(api + "read", {**scope, "target": entries[0]["uri"]})
                self.assertEqual(result, {"text": "The superintendent checks access.", "truncated": False})
                with Connector(endpoint) as client:
                    with self.assertRaises(ValueError):
                        client.request("resources/read", {"uri": "benchlm-folder:///%2E%2E%20/outside.txt"})
                self.assertNotIn("mcp_endpoint", post(api + "save", {**scope, "endpoint": ""}))
                with self.assertRaises(HTTPError):
                    post(api + "browse", scope)

    def test_streamed_tool_results_and_annotations(self):
        calls = []

        class Fixture(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_DELETE(self):
                calls.append(("DELETE", self.headers.get("MCP-Session-Id")))
                self.send_response(200)
                self.end_headers()

            def do_POST(self):
                message = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                method = message["method"]
                if method != "initialize" and (
                    self.headers.get("MCP-Session-Id") != "test-session"
                    or self.headers.get("MCP-Protocol-Version") != "2025-03-26"
                ):
                    self.send_error(400)
                    return
                if method == "notifications/initialized":
                    self.send_response(202)
                    self.end_headers()
                    return
                if method == "initialize":
                    result = {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}}
                elif method == "tools/list" and not message["params"].get("cursor"):
                    result = {"tools": [{"name": "write", "annotations": {"readOnlyHint": False}}], "nextCursor": "next"}
                elif method == "tools/list":
                    result = {"tools": [{"name": "lookup", "annotations": {"readOnlyHint": True}}]}
                else:
                    calls.append((method, message["params"]))
                    result = {"content": [{"type": "text", "text": "Matching document"}]}
                response = {"jsonrpc": "2.0", "id": message["id"], "result": result}
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("MCP-Session-Id", "test-session")
                self.end_headers()
                self.wfile.write(b": keepalive\n\ndata: " + json.dumps(response).encode() + b"\n\n")

        server = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
        endpoint = f"http://127.0.0.1:{server.server_port}/mcp"
        with running(server):
            self.assertEqual([tool["name"] for tool in connector_action(endpoint, "browse")["tools"]], ["lookup"])
            with self.assertRaises(ValueError):
                connector_action(endpoint, "call", "write", {})
            self.assertEqual(connector_action(endpoint, "call", "lookup", {"name": "Manual"})["text"], "Matching document")
        self.assertEqual([call for call in calls if call[0] == "tools/call"],
                         [("tools/call", {"name": "lookup", "arguments": {"name": "Manual"}})])
        self.assertTrue(all(call[1] == "test-session" for call in calls if call[0] == "DELETE"))

    def test_loopback_endpoint_required(self):
        self.assertEqual(connector_endpoint("http://localhost:8765/mcp"), "http://127.0.0.1:8765/mcp")
        for url in ("http://example.org:80/mcp", "http://127.0.0.1/mcp", "http://127.0.0.1:9/mcp?q=x",
                    "http://name@127.0.0.1:8765/mcp", "https://127.0.0.1:8765/mcp"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                connector_endpoint(url)
