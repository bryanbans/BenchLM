"""Standalone native desktop GUI entrypoint for BenchLM (`BenchLM.exe` / `BenchLM.app`).

Runs the local BenchLM HTTP/API server on a background thread and opens a native
OS WebView window via `pywebview` (Edge WebView2 on Windows, WKWebView on macOS)
with zero terminal window. Closing the window cleanly shuts down `llama-server`.
"""

from __future__ import annotations

import socket
import sys
import threading
import time
import webbrowser

if len(sys.argv) >= 2 and sys.argv[1] == "--sandbox-worker":
    from benchlm.sandbox import sandbox_worker_main

    raise SystemExit(sandbox_worker_main(sys.argv[2:]))

from benchlm.models import load_catalog
from benchlm.server import create_server


def _pick_port(preferred: int = 4141) -> int:
    for port in (preferred, preferred + 10, preferred + 20, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
            except OSError:
                continue
    return preferred


def main() -> int:
    port = _pick_port(4141)
    server, engine = create_server(host="127.0.0.1", port=port)

    # Start HTTP server immediately so the UI loads without waiting for model weights
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    # Launch the default model asynchronously on a background thread
    catalog = load_catalog()
    initial_model = engine.config.default_model or catalog[0].id
    def start_default_model() -> None:
        try:
            engine.launch(initial_model, automatic=True)
        except (OSError, ValueError) as exc:
            engine.state.lifecycle = "error"
            engine.state.last_error = str(exc)

    threading.Thread(target=start_default_model, daemon=True).start()

    url = f"http://127.0.0.1:{port}"

    try:
        try:
            import webview  # type: ignore

            webview.settings["ALLOW_DOWNLOADS"] = True
            webview.create_window(
                "BenchLM",
                url=url,
                width=1280,
                height=840,
                min_size=(960, 640),
                background_color="#08090c",
            )
            # On Windows, prefer Edge WebView2; on macOS, WKWebView is automatic
            gui_hint = {"win32": "edgechromium", "linux": "gtk"}.get(sys.platform)
            webview.start(gui=gui_hint)
        except Exception:
            # Graceful fallback if WebView runtime is missing
            webbrowser.open(url)
            while True:
                time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        engine.stop()
        server.shutdown()
        server.server_close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
