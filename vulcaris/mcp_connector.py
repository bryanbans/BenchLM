"""User-directed MCP over loopback Streamable HTTP."""
from __future__ import annotations

import http.client
import ipaddress
import json
import time
from urllib.parse import urlsplit, urlunsplit

from vulcaris import __version__

PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26")
MAX_RESPONSE = 512 * 1024
MAX_TEXT = 32_000


def connector_endpoint(value: str) -> str:
    value = value.strip()
    if len(value) > 512 or any(ord(char) < 33 or ord(char) > 126 for char in value):
        raise ValueError("Enter a valid local MCP endpoint.")
    try:
        url = urlsplit(value)
        host = "127.0.0.1" if url.hostname == "localhost" else url.hostname
        if (url.scheme != "http" or not host or not ipaddress.ip_address(host).is_loopback
                or not url.port or url.username is not None or url.query or url.fragment):
            raise ValueError()
    except ValueError:
        raise ValueError("Use a loopback HTTP URL with a port, such as http://127.0.0.1:8765/mcp.") from None
    address = f"[{host}]" if ":" in host else host
    return urlunsplit(("http", f"{address}:{url.port}", url.path or "/", "", ""))


class Connector:
    def __init__(self, endpoint: str):
        self.url = urlsplit(connector_endpoint(endpoint))
        self.session: str | None = None
        self.protocol: str | None = None
        self.capabilities: dict = {}
        self.request_id = 0
        self.deadline = time.monotonic() + 15

    def __enter__(self):
        try:
            result = self.request("initialize", {
                "protocolVersion": PROTOCOLS[0], "capabilities": {},
                "clientInfo": {"name": "Vulcaris", "version": __version__},
            })
            version = result.get("protocolVersion")
            if version not in PROTOCOLS:
                raise ValueError("This MCP server uses an unsupported protocol version.")
            self.protocol = version
            self.capabilities = result.get("capabilities") or {}
            self._exchange("POST", {"jsonrpc": "2.0", "method": "notifications/initialized"})
            return self
        except Exception:
            self.__exit__()
            raise

    def __exit__(self, *_):
        if self.session:
            try:
                self._exchange("DELETE")
            except ValueError:
                pass

    def request(self, method: str, params: dict | None = None) -> dict:
        self.request_id += 1
        return self._exchange("POST", {
            "jsonrpc": "2.0", "id": self.request_id, "method": method,
            "params": params or {},
        })

    def _exchange(self, verb: str, message: dict | None = None) -> dict:
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ValueError("The local MCP server timed out.")
        request_id = (message or {}).get("id")
        headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
        if self.protocol:
            headers["MCP-Protocol-Version"] = self.protocol
        if self.session:
            headers["MCP-Session-Id"] = self.session
        connection = http.client.HTTPConnection(self.url.hostname, self.url.port, timeout=min(5, remaining))
        try:
            connection.request(verb, self.url.path, json.dumps(message).encode() if message else None, headers)
            with connection.getresponse() as response:
                if response.status >= 300:
                    raise ValueError(f"The local MCP server returned HTTP {response.status}.")
                if request_id is None:
                    return {}
                if message["method"] == "initialize":
                    session = response.getheader("MCP-Session-Id")
                    if session and (len(session) > 512 or not all(33 <= ord(c) <= 126 for c in session)):
                        raise ValueError("The MCP server returned an invalid session identifier.")
                    self.session = session
                if response.headers.get_content_type() == "text/event-stream":
                    reply = self._event_reply(response, request_id)
                elif response.headers.get_content_type() == "application/json":
                    reply = json.loads(self._read_limited(response))
                else:
                    raise ValueError("The endpoint did not return an MCP response.")
        except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("Could not read a response from the local MCP server.") from exc
        finally:
            connection.close()
        if not isinstance(reply, dict) or reply.get("jsonrpc") != "2.0" or reply.get("id") != request_id:
            raise ValueError("The MCP server returned an unexpected response.")
        if "error" in reply:
            raise ValueError("The MCP server rejected the request.")
        if not isinstance(reply.get("result"), dict):
            raise ValueError("The MCP server returned an invalid result.")
        return reply["result"]

    def _read_limited(self, response) -> bytes:
        data = bytearray()
        while time.monotonic() < self.deadline:
            chunk = response.read1(min(8192, MAX_RESPONSE + 1 - len(data)))
            if not chunk:
                return bytes(data)
            data.extend(chunk)
            if len(data) > MAX_RESPONSE:
                raise ValueError("The MCP result exceeded the size limit.")
        raise ValueError("The local MCP server timed out.")

    def _event_reply(self, response, request_id: int) -> dict:
        data = []
        remaining = MAX_RESPONSE
        while time.monotonic() < self.deadline and remaining > 0:
            line = response.readline(remaining + 1)
            if not line:
                break
            remaining -= len(line)
            if remaining < 0:
                break
            if line.startswith(b"data:"):
                data.append(line[5:].strip())
            elif not line.strip() and data:
                reply = json.loads(b"\n".join(data))
                data.clear()
                if isinstance(reply, dict) and reply.get("id") == request_id and "method" not in reply:
                    return reply
        raise ValueError("No complete MCP result was received within the limits.")

    def entries(self, kind: str) -> list[dict]:
        if kind not in self.capabilities:
            return []
        entries = []
        cursor = None
        for _ in range(5):
            result = self.request(f"{kind}/list", {"cursor": cursor} if cursor else {})
            entries.extend(row for row in result.get(kind, []) if isinstance(row, dict))
            cursor = result.get("nextCursor")
            if not cursor:
                break
        return entries[:200]


def readonly_tool(tool: dict) -> bool:
    hints = tool.get("annotations")
    return (
        isinstance(hints, dict) and hints.get("readOnlyHint") is True
        and hints.get("destructiveHint") is not True and hints.get("openWorldHint") is not True
    )


def connector_action(endpoint: str, action: str, target: str = "", arguments: dict | None = None) -> dict:
    with Connector(endpoint) as client:
        if action == "browse":
            return {
                "resources": client.entries("resources"),
                "tools": [tool for tool in client.entries("tools") if readonly_tool(tool)],
            }
        if action == "read" and target:
            if not any(entry.get("uri") == target for entry in client.entries("resources")):
                raise ValueError("This resource is not listed by the connector.")
            result = client.request("resources/read", {"uri": target})
            items = result.get("contents", [])
        elif action == "call" and target and isinstance(arguments, dict):
            if not any(tool.get("name") == target and readonly_tool(tool) for tool in client.entries("tools")):
                raise ValueError("This tool is not listed as read-only by the connector.")
            result = client.request("tools/call", {"name": target, "arguments": arguments})
            if result.get("isError"):
                raise ValueError("The connector tool reported an error.")
            items = result.get("content", [])
        else:
            raise ValueError("Choose a resource or read-only tool.")
        texts = [item["text"] for item in items if isinstance(item, dict) and isinstance(item.get("text"), str)]
        if not texts and isinstance(result.get("structuredContent"), dict):
            texts.append(json.dumps(result["structuredContent"], ensure_ascii=False, indent=2))
        full = "\n\n".join(texts)
        if not full.strip():
            raise ValueError("This result has no text to attach.")
        return {"text": full[:MAX_TEXT], "truncated": len(full) > MAX_TEXT}
