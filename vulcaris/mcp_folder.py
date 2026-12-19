"""A loopback MCP resource server for a folder the user selects."""
from __future__ import annotations

import json
import os
import secrets
import stat
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PureWindowsPath
from urllib.parse import quote, unquote

from vulcaris import __version__
from vulcaris.mcp_connector import MAX_TEXT, PROTOCOLS

SCHEME = "vulcaris-folder:///"
LEGACY_SCHEME = "benchlm-folder:///"
TEXT_TYPES = {
    ".txt", ".md", ".rst", ".csv", ".json", ".toml", ".yaml", ".yml",
    ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".sql",
    ".go", ".rs", ".java", ".cs", ".c", ".h", ".cpp",
}
SKIP_DIRS = {"node_modules", "dist", "build", "__pycache__", "vendor"}


def _link_like(path: Path) -> bool:
    status = path.lstat()
    return stat.S_ISLNK(status.st_mode) or bool(
        getattr(status, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _permitted(path: Path) -> bool:
    return not path.name.startswith(".") and path.name.lower() not in SKIP_DIRS


def _resources(root: Path) -> list[dict]:
    resources = []
    visited = 0
    for directory, dirs, files in os.walk(root):
        parent = Path(directory)
        dirs[:] = sorted(name for name in dirs if _permitted(parent / name) and not _link_like(parent / name))
        visited += 1
        for name in sorted(files):
            file = parent / name
            if _permitted(file) and file.suffix.lower() in TEXT_TYPES and not _link_like(file) and file.is_file():
                relative = file.relative_to(root).as_posix()
                resources.append({"name": relative, "uri": SCHEME + quote(relative), "mimeType": "text/plain"})
                if len(resources) == 200:
                    return resources
        if visited >= 500:
            break
    return resources


def _resource_text(root: Path, uri: str) -> str:
    scheme = LEGACY_SCHEME if uri.startswith(LEGACY_SCHEME) else SCHEME
    if not uri.startswith(scheme):
        raise ValueError("Unknown resource.")
    relative = unquote(uri[len(scheme):])
    parts = relative.split("/")
    if "\\" in relative or ":" in relative or any(
        not part or part.endswith((".", " ")) or not _permitted(Path(part)) or PureWindowsPath(part).is_reserved()
        for part in parts
    ):
        raise ValueError("Unknown resource.")
    path = root
    for part in parts:
        path /= part
        if _link_like(path):
            raise ValueError("Linked files are outside this connector’s scope.")
    if path.suffix.lower() not in TEXT_TYPES or not path.is_file():
        raise ValueError("Unknown text resource.")
    with path.open("r", encoding="utf-8-sig") as file:
        text = file.read(MAX_TEXT + 1)
    if len(text) > MAX_TEXT:
        raise ValueError("Choose a text resource with at most 32,000 characters.")
    return text


def create_folder_server(folder: str, port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    root = Path(folder).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose an existing folder.")
    endpoint = "/mcp/" + secrets.token_urlsafe(24)

    class FolderHandler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if self.path != endpoint:
                self.send_error(404)
                return
            if self.headers.get("Origin") or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                self.send_error(403)
                return
            request_id = None
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 32_768:
                    raise ValueError("Expected a small JSON-RPC request.")
                message = json.loads(self.rfile.read(length))
                if message.get("jsonrpc") != "2.0":
                    raise ValueError("Expected JSON-RPC 2.0.")
                request_id = message.get("id")
                method = message.get("method")
                params = message.get("params") or {}
                if method == "notifications/initialized":
                    self.send_response(202)
                    self.end_headers()
                    return
                if method == "initialize":
                    requested = params.get("protocolVersion")
                    result = {
                        "protocolVersion": requested if requested in PROTOCOLS else PROTOCOLS[0],
                        "capabilities": {"resources": {}},
                        "serverInfo": {"name": "Vulcaris folder", "version": __version__},
                    }
                elif method == "resources/list":
                    result = {"resources": _resources(root)}
                elif method == "resources/read":
                    uri = params["uri"]
                    result = {"contents": [{"uri": uri, "mimeType": "text/plain", "text": _resource_text(root, uri)}]}
                elif method == "ping":
                    result = {}
                else:
                    self.reply(request_id, error={"code": -32601, "message": "Method not found."})
                    return
                self.reply(request_id, result=result)
            except (AttributeError, KeyError, OSError, ValueError, TypeError):
                self.reply(request_id, error={"code": -32602, "message": "Could not read the requested resource."})

        def do_GET(self):
            self.send_error(405)

        def reply(self, request_id, **body):
            data = json.dumps({"jsonrpc": "2.0", "id": request_id, **body}, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", port), FolderHandler)
    return server, f"http://127.0.0.1:{server.server_port}{endpoint}"
