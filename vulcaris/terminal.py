"""Interactive terminal workspace for the existing Vulcaris engine and loopback API."""

from __future__ import annotations

import codecs
from contextlib import contextmanager
import json
import math
import os
from queue import Empty, Queue
import re
import select
import shlex
import shutil
import sys
import threading
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from vulcaris import __version__
from vulcaris.engine import build_integration_snippets
from vulcaris.storage import load_config


VIEWS = ("Chat", "Models", "Activity", "Logs", "Connect")
COLORS = {
    "brand": "1;38;5;215", "strong": "1;38;5;255", "muted": "38;5;248",
    "good": "38;5;114", "warn": "38;5;221", "bad": "38;5;210",
    "active": "1;30;48;5;215",
}
POSIX_KEYS = {
    "\x1b[A": "up", "\x1b[B": "down", "\x1b[C": "right", "\x1b[D": "left",
    "\x1b[H": "home", "\x1b[F": "end", "\x1b[1~": "home", "\x1b[4~": "end",
    "\x1b[3~": "delete",
}
WINDOWS_KEYS = {
    "H": "up", "P": "down", "K": "left", "M": "right", "G": "home", "O": "end", "S": "delete",
}
CONTROL_KEYS = {"\r": "enter", "\n": "enter", "\t": "tab", "\x7f": "backspace",
                "\b": "backspace", "\x03": "quit", "\x04": "quit"}


def _safe(text) -> str:
    """Keep terminal escape and bidi formatting out of model and log output."""
    return "".join(c if c in "\n\t" or not unicodedata.category(c).startswith("C") else " "
                   for c in str(text)).expandtabs(4)


def _cell_width(value: str) -> int:
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1
               for c in value)


def _clip(value: str, width: int) -> str:
    end = 0
    for char in value:
        width -= _cell_width(char)
        if width < 0:
            break
        end += 1
    return value[:end]


def _wrap(value, width: int) -> list[str]:
    rows = []
    for line in _safe(value).split("\n"):
        current = ""
        cells = 0
        for word in re.findall(r"\S+|\s+", line):
            size = _cell_width(word)
            if cells and cells + size > width:
                rows.append(current.rstrip())
                current, cells = "", 0
            if not current and word.isspace() and rows:
                continue
            for char in word:
                size = _cell_width(char)
                if cells + size > width:
                    rows.append(current)
                    current, cells = "", 0
                current += char
                cells += size
        rows.append(current.rstrip())
    return rows


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LocalAPI:
    def __init__(self, port: int, key: str = ""):
        self.base = f"http://127.0.0.1:{port}"
        self.key = key
        self.opener = build_opener(ProxyHandler({}), _NoRedirect)

    def open(self, path: str, data=None, timeout: float = 3):
        headers = {"User-Agent": "Vulcaris-Terminal", "Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        encoded = None if data is None else json.dumps(data).encode()
        try:
            return self.opener.open(Request(self.base + path, encoded, headers), timeout=timeout)
        except HTTPError as exc:
            with exc:
                try:
                    message = json.load(exc).get("error", "")
                    if isinstance(message, dict):
                        message = message.get("message", "")
                except (ValueError, AttributeError):
                    message = ""
            raise ValueError(message or f"Local endpoint returned HTTP {exc.code}.") from exc
        except (URLError, TimeoutError) as exc:
            raise ValueError("The local Vulcaris endpoint is unavailable.") from exc

    def json(self, path: str, data=None, timeout: float = 3):
        with self.open(path, data, timeout) as response:
            return json.load(response)


@contextmanager
def _terminal():
    if os.name == "nt":
        import ctypes
        import msvcrt
        from ctypes import wintypes

        kernel = ctypes.windll.kernel32
        kernel.GetConsoleMode.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.SetConsoleMode.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        handle = msvcrt.get_osfhandle(sys.stdout.fileno())
        previous = wintypes.DWORD()
        if not kernel.GetConsoleMode(handle, ctypes.byref(previous)):
            raise ValueError("Use a Windows terminal with virtual terminal support.")
        if not kernel.SetConsoleMode(handle, previous.value | 0x0004):
            raise ValueError("Could not enable virtual terminal support.")
    else:
        import termios
        import tty

        handle = sys.stdin.fileno()
        previous = termios.tcgetattr(handle)
        tty.setcbreak(handle)

    try:
        sys.stdout.write("\x1b[?1049h\x1b[?25l")
        sys.stdout.flush()
        yield
    finally:
        try:
            sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
            sys.stdout.flush()
        finally:
            if os.name == "nt":
                kernel.SetConsoleMode(handle, previous.value)
            else:
                termios.tcsetattr(handle, termios.TCSADRAIN, previous)


class KeyReader:
    def __init__(self):
        self.decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.pending = ""
        self.surrogate = ""

    def keys(self):
        if os.name == "nt":
            import msvcrt

            while msvcrt.kbhit():
                char = msvcrt.getwch()
                if char in ("\x00", "\xe0"):
                    yield WINDOWS_KEYS.get(msvcrt.getwch(), "")
                elif "\ud800" <= char <= "\udbff":
                    self.surrogate = char
                elif self.surrogate and "\udc00" <= char <= "\udfff":
                    yield (self.surrogate + char).encode("utf-16", "surrogatepass").decode("utf-16")
                    self.surrogate = ""
                else:
                    self.surrogate = ""
                    if char != "\x1b":
                        yield CONTROL_KEYS.get(char, char)
            return
        fd = sys.stdin.fileno()
        if not select.select([fd], [], [], 0)[0]:
            return
        raw = os.read(fd, 4096)
        if not raw:
            yield "quit"
            return
        self.pending += self.decoder.decode(raw)
        while self.pending:
            if self.pending.startswith("\x1b"):
                matched = next((key for key in POSIX_KEYS if self.pending.startswith(key)), None)
                if matched:
                    yield POSIX_KEYS[matched]
                    self.pending = self.pending[len(matched):]
                    continue
                if self.pending != "\x1b" and any(key.startswith(self.pending) for key in POSIX_KEYS):
                    break
                unknown = re.match(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|O.)", self.pending)
                self.pending = self.pending[len(unknown[0]) if unknown else 1:]
                continue
            char, self.pending = self.pending[0], self.pending[1:]
            yield CONTROL_KEYS.get(char, char)


def _installed(model: dict) -> bool:
    return bool(model.get("local_path") and (not model.get("mmproj_filename") or model.get("local_mmproj_path")))


def _fmt(value, unit: str, places: int = 1) -> str:
    if isinstance(value, (float, int)) and math.isfinite(value):
        return f"{value:.{places}f} {unit}"
    return "unavailable"


def _meter(used, total) -> str:
    if not isinstance(used, (int, float)) or not isinstance(total, (int, float)) or total <= 0:
        return ""
    if not math.isfinite(used) or not math.isfinite(total):
        return ""
    filled = round(16 * max(0.0, min(1.0, used / total)))
    return "█" * filled + "░" * (16 - filled) + "  "


class Workspace:
    def __init__(self, api: LocalAPI, attached: bool, color: bool):
        self.api = api
        self.attached = attached
        self.color = color
        self.view = 0
        self.data: dict = {}
        self.notice = ""
        self.poll_error = ""
        self.busy = ""
        self.chatting = False
        self.partial = ""
        self.history: list[dict[str, str]] = []
        self.events: Queue = Queue()
        self.stop = threading.Event()
        self.cancel = threading.Event()
        self.draft = ""
        self.cursor = 0
        self.offset = 0
        self.recommendation = None

    def _worker(self, operation):
        threading.Thread(target=operation, daemon=True).start()

    def poll(self):
        self._worker(self._poll)

    def _poll(self):
        hardware_due = 0.0
        catalog_due = 0.0
        while not self.stop.is_set():
            try:
                patch = {"status": self.api.json("/api/status"),
                         "downloads": self.api.json("/api/downloads")}
                try:
                    patch["activity"] = self.api.json("/api/activity")
                    patch["activity_error"] = ""
                except ValueError as exc:
                    patch["activity_error"] = str(exc)
                now = time.monotonic()
                if now >= hardware_due:
                    patch["hardware"] = self.api.json("/api/hardware?refresh=1", timeout=8)
                    patch["airlock"] = self.api.json("/api/airlock")
                    hardware_due = now + 4
                if now >= catalog_due:
                    patch["models"] = self.api.json("/api/models")["models"]
                    catalog_due = now + 4
                self.events.put(("snapshot", patch))
            except (ValueError, OSError, KeyError) as exc:
                self.events.put(("poll_error", str(exc)))
            self.stop.wait(0.8)

    @property
    def status(self):
        return self.data.get("status", {})

    @property
    def model(self):
        return self.status.get("active_model") or {}

    @property
    def ready(self):
        return (not self.poll_error and self.status.get("lifecycle") == "ready"
                and self.status.get("backend_mode") == "llama-server")

    def command(self, text: str) -> bool:
        name, _, tail = text.partition(" ")
        tail = tail.strip()
        if name == "/quit":
            return not self._can_exit()
        if name == "/chat":
            self.view, self.offset = 0, 0
            return True
        if name == "/clear":
            if not self.chatting:
                self.history.clear()
                self.offset = 0
            return True
        if name == "/cancel":
            if self.chatting:
                self.cancel.set()
                self.notice = "Cancelling after the next streamed event..."
            return True
        if name == "/help":
            self.notice = "Tab switches views. Up/Down scroll. /clear resets chat. /cancel stops a reply. /quit exits."
            return True
        if name == "/recommend":
            self.view, self.offset = 1, 0
            self._job("Finding a model for this PC", "/api/recommend?workload=chat")
            return True
        if name not in ("/setup", "/repair", "/pull", "/pause", "/resume", "/start", "/cpu", "/offline"):
            self.notice = "Unknown command. Type /help, or see Models for engine and model commands."
            return True
        self.view, self.offset = 1, 0
        if self.attached:
            self.notice = "This engine is shared. Use its original desktop or terminal session to change models or install files."
            return True
        if name == "/offline":
            if tail in ("on", "off"):
                self._job("Updating Offline Lock", "/api/airlock", {"airlock_locked": tail == "on"})
            else:
                self.notice = "Type /offline on or /offline off."
            return True
        if name in ("/setup", "/repair"):
            if name == "/setup" and self.data.get("hardware", {}).get("llama_server_path"):
                self.notice = "The engine is installed. Use /start MODEL, or /repair to reinstall the engine."
            else:
                self._job("Installing and verifying the local engine", "/api/setup", {}, timeout=900)
            return True
        model_id = tail or (self.model.get("id") if name == "/cpu" else
                            (self.recommendation or {}).get("model", {}).get("id"))
        if not model_id:
            self.notice = "Include a model ID, or use /recommend to pick one first."
            return True
        if name in ("/pull", "/pause", "/resume"):
            action = {"/pull": "start", "/pause": "pause", "/resume": "resume"}[name]
            self._job("Updating the model download", "/api/downloads/" + action, {"model_id": model_id})
            return True
        if not self.data.get("hardware", {}).get("llama_server_path"):
            self.notice = "Install the local engine with /setup before starting a model."
            return True
        if not any(row["model"]["id"] == model_id and _installed(row["model"])
                   for row in self.data.get("models", [])):
            self.notice = "The model or companion files are missing. Run /pull MODEL, then start after verification."
            return True
        if self.status.get("lifecycle") == "loading":
            self.notice = "Wait for the model already starting."
            return True
        payload = {"model_id": model_id, "automatic": True}
        if name == "/cpu":
            payload.update(gpu_offload=False, context_length=2048)
        self._job("Starting " + model_id, "/api/launch", payload, timeout=90)
        return True

    def _can_exit(self):
        if self.busy:
            self.notice = "A setup operation is running. Wait for it to finish before quitting."
            return False
        return True

    def _job(self, label: str, path: str, payload=None, timeout: float = 8):
        if self.busy or self.chatting:
            self.notice = "Wait for the current operation to finish."
            return
        self.busy, self.notice = label, ""
        def run():
            try:
                self.events.put(("job", (path, self.api.json(path, payload, timeout))))
            except (ValueError, OSError) as exc:
                self.events.put(("job_error", str(exc)))
        self._worker(run)

    def _chat(self, prompt: str):
        if self.busy or self.chatting:
            self.notice = "Wait for the current operation or type /cancel."
            return False
        if not self.ready:
            self.notice = "No live model is ready. Press Tab for Models and follow the setup steps."
            return False
        payload = {"model": self.model["id"], "messages": [*self.history, {"role": "user", "content": prompt}],
                   "stream": True}
        self.chatting, self.partial, self.notice = True, "", ""
        self.cancel.clear()
        self.view, self.offset = 0, 0

        def stream():
            complete = False
            chunks = []
            try:
                with self.api.open("/v1/chat/completions", payload, timeout=180) as response:
                    for raw in response:
                        if self.cancel.is_set() or self.stop.is_set():
                            break
                        line = raw.strip()
                        if not line.startswith(b"data:"):
                            continue
                        data = line[5:].strip()
                        if data == b"[DONE]":
                            complete = True
                            break
                        packet = json.loads(data)
                        if packet.get("error"):
                            raise ValueError(str(packet["error"]))
                        for choice in packet.get("choices", []):
                            text = (choice.get("delta") or {}).get("content")
                            if text:
                                chunks.append(text)
                                self.events.put(("chunk", text))
                text = "".join(chunks)
                self.events.put(("reply", (prompt, text, complete)))
            except (ValueError, OSError, TimeoutError) as exc:
                self.events.put(("chat_error", str(exc)))
        self._worker(stream)
        self.pending_prompt = prompt
        return True

    def drain(self):
        while True:
            try:
                kind, value = self.events.get_nowait()
            except Empty:
                return
            if kind == "snapshot":
                self.data.update(value)
                self.poll_error = ""
            elif kind == "poll_error":
                self.poll_error = value
            elif kind == "chunk":
                self.partial += value
            elif kind == "reply":
                prompt, text, complete = value
                if complete and text.strip():
                    self.history.extend([{"role": "user", "content": prompt},
                                         {"role": "assistant", "content": text}])
                self.notice = ("" if complete and text.strip() else
                               "Reply cancelled." if self.cancel.is_set() else "No complete text reply. Check Logs.")
                if not complete or not text.strip():
                    self.draft, self.cursor = self.draft or prompt, len(self.draft or prompt)
                self.chatting, self.partial = False, ""
            elif kind == "chat_error":
                self.chatting, self.partial, self.notice = False, "", value
                if not self.draft:
                    self.draft = self.pending_prompt
                    self.cursor = len(self.draft)
            elif kind == "job_error":
                self.busy, self.notice = "", value
            elif kind == "job":
                path, result = value
                self.busy = ""
                if path.startswith("/api/recommend"):
                    self.recommendation = result
                elif path == "/api/launch":
                    self.data["status"] = result
                    self.notice = result.get("last_error") or "Model requested. Chat is available when the engine is ready."
                elif path == "/api/setup":
                    self.notice = "Engine verified. Download or start a model in this view."
                elif path == "/api/airlock":
                    self.data["airlock"] = result
                    self.notice = "Offline Lock is " + ("on." if result.get("airlock_locked") else "off.")
                elif path == "/api/downloads/pause":
                    self.notice = "Download paused." if result.get("paused") else "No matching active download."
                else:
                    self.notice = "Download requested. Progress appears in Models."

    def handle(self, key: str) -> bool:
        if key == "quit":
            return not self._can_exit()
        if key == "enter":
            text = self.draft.strip()
            if not text:
                if self.view == 1 and not self.attached and not self.busy and not self.chatting:
                    return self.command(self._model_action()[0])
                return True
            if text.startswith("/"):
                self.draft, self.cursor = "", 0
                return self.command(text)
            if self._chat(text):
                self.draft, self.cursor = "", 0
        elif key == "tab":
            self.view, self.offset = (self.view + 1) % len(VIEWS), 0
        elif key in ("up", "down"):
            direction = 1 if key == "up" else -1
            if self.view not in (0, 3):
                direction = -direction
            self.offset = max(0, min(getattr(self, "max_scroll", 0),
                                     self.offset + direction))
        elif key in ("left", "right", "home", "end"):
            moves = {"left": max(0, self.cursor-1), "right": min(len(self.draft), self.cursor+1),
                     "home": 0, "end": len(self.draft)}
            self.cursor = moves[key]
        elif key == "backspace" and self.cursor:
            self.draft = self.draft[:self.cursor-1] + self.draft[self.cursor:]
            self.cursor -= 1
        elif key == "delete":
            self.draft = self.draft[:self.cursor] + self.draft[self.cursor+1:]
        elif len(key) == 1 and key.isprintable() and len(self.draft) < 8000:
            self.draft = self.draft[:self.cursor] + key + self.draft[self.cursor:]
            self.cursor += 1
        return True

    def _chat_lines(self):
        rows = []
        if not self.history and not self.chatting:
            rows = [("LOCAL CHAT", "brand"), ("", ""),
                    ("Start a conversation with the model running on this computer.", ""),
                    ("This session keeps its chat in memory. Type /clear to clear it.", "muted")]
            if not self.ready:
                rows += [("", ""), ("Press Tab for Models, or type /recommend to get started.", "warn")]
        for msg in self.history:
            rows += [("YOU" if msg["role"] == "user" else "VULCARIS", "brand"),
                     (msg["content"], ""), ("", "")]
        if self.chatting:
            rows += [("YOU", "brand"), (self.pending_prompt, ""), ("", ""),
                     ("VULCARIS   STREAMING", "good"), (self.partial or "Waiting for the first token...", "")]
        return rows

    def _model_action(self) -> tuple[str, str]:
        if self.data.get("airlock", {}).get("airlock_locked") and not self.data.get("hardware", {}).get("llama_server_path"):
            return "/help", "Type /offline off to allow the engine download."
        if not self.data.get("hardware", {}).get("llama_server_path"):
            return "/setup", "Enter installs the local engine"
        rec = self.recommendation
        if rec and rec["can_start"]:
            model_id = rec["model"]["id"]
            if self.ready and self.model.get("id") == model_id:
                return "/chat", "Enter opens chat with the running model"
            if self._recommendation_installed():
                return "/start", "Enter starts the recommended model"
            if self.data.get("airlock", {}).get("airlock_locked"):
                return "/help", "Type /offline off to allow the model download."
            return "/pull", "Enter downloads the recommended model"
        return "/recommend", "Enter recommends a model"

    def _recommendation_installed(self) -> bool:
        model_id = self.recommendation["model"]["id"]
        return any(row["model"]["id"] == model_id and _installed(row["model"])
                   for row in self.data.get("models", []))

    def _model_lines(self):
        rows = [("MODEL WORKBENCH", "brand"), ("", "")]
        if self.attached:
            rows += [("Attached session. Change models from its original session.", "muted"),
                     ("/recommend   Find a model that fits this PC", "strong")]
        else:
            if not self.data.get("hardware", {}).get("llama_server_path"):
                rows.append(("1   /setup             Install and verify the local engine", "warn"))
            else:
                rows.append(("1   Local engine installed", "good"))
            rows += [("2   /recommend         Find a model that fits", "strong"),
                     ("3   /pull MODEL        Download and verify weights", "strong"),
                     ("4   /start MODEL       Start an installed model", "strong"),
                     ("", ""), (self._model_action()[1], "brand"),
                     ("/pause MODEL  ·  /resume MODEL  ·  /offline on|off", "muted")]
        rows.append(("", ""))
        if self.recommendation:
            rec = self.recommendation
            rows.append(("Recommended   " + rec["model"]["id"] + "  |  " + rec["plan"]["fit_label"], "brand"))
            rows.append(("Installed. Type /start." if self._recommendation_installed() else
                         f"{rec['download_gb']:.2f} GiB to download. Type /pull." if rec["can_start"] else
                         "The planner could not find a usable fit on this computer.", "muted"))
        if self.status.get("last_error"):
            rows += [(self.status["last_error"], "bad"),
                     ("Check Logs. /cpu retries on CPU with a short context. /repair reinstalls the engine.", "warn")]
        for job in self.data.get("downloads", {}).get("jobs", []):
            name = job.get("model_id", "Model")
            status = job.get("status", "unknown")
            detail = f" · {job['percent']:.0f}%" if isinstance(job.get("percent"), (int, float)) else ""
            rows.append((f"{name}   {status}{detail}" + (" · " + job["error"] if job.get("error") else ""), "warn"))
        models = self.data.get("models", [])
        installed = [item for item in models if _installed(item["model"])]
        rest = [item for item in models if not _installed(item["model"])]
        rows += [("", ""), ("INSTALLED" if installed else "No installed models found.", "brand")]
        for item in installed:
            rows.append((f"  {item['model']['id']}  ·  {item['plan']['fit_label']}", ""))
        rows.append(("", ""))
        rows.append(("CATALOG", "brand"))
        for item in rest:
            rows.append((f"  {item['model']['id']}  ·  {item['model']['size_gb']:.2f} GiB", "muted"))
        return rows

    def _activity_lines(self):
        hardware = self.data.get("hardware", {})
        activity = self.data.get("activity", {})
        used = hardware.get("gpu_vram_used_gb")
        total = hardware.get("gpu_vram_gb")
        gpu_memory = (f"{_fmt(used, 'GiB')} / {_fmt(total, 'GiB')}" if total else "unavailable")
        rows = [("LIVE ACTIVITY", "brand"), ("", ""),
                (str(hardware.get("gpu_name", "GPU unavailable")), "strong"),
                ("GPU memory   " + _meter(used, total) + gpu_memory, "brand"),
                ("System RAM   " + _meter(hardware.get("ram_used_gb"), hardware.get("ram_total_gb")) +
                 _fmt(hardware.get("ram_used_gb"), "GiB") + " / " +
                 _fmt(hardware.get("ram_total_gb"), "GiB"), ""),
                ("GPU use      " + _fmt(hardware.get("gpu_utilization_pct"), "%", 0), "muted"),
                ("CPU          " + str(hardware.get("cpu_name", "unavailable")), "muted"), ("", ""),
                ("REQUESTS", "brand")]
        if self.data.get("activity_error"):
            return rows + [(self.data["activity_error"], "warn")]
        rows += [(f"{activity.get('active', 0)} in flight  |  {activity.get('requests', 0)} recent  |  "
                  f"{activity.get('tool_calls', 0)} tool calls", "strong"),
                 ("Median first token   " + _fmt(activity.get("median_ttft_ms"), "ms") +
                  "    Median generation   " + _fmt(activity.get("median_generation_tok_s"), "tok/s"), "muted"), ("", "")]
        for row in activity.get("recent", []):
            state = row.get("outcome", "?")
            rows.append((f"{str(row.get('timestamp', ''))[11:19]}  {row.get('client', '?')}  |  "
                         f"{row.get('protocol', '?')}  |  {state}  |  "
                         f"{_fmt(row.get('elapsed_ms'), 'ms')}", "good" if state == "ok" else "warn"))
        if not activity.get("recent"):
            rows.append(("Send a chat message or connect a coding client to see requests here.", "muted"))
        return rows

    def _log_lines(self):
        rows = [("ENGINE LOG", "brand"), ("Recent engine output. Terminal control characters are filtered.", "muted"), ("", "")]
        return rows + [(line, "bad" if "ERROR" in line else "") for line in self.status.get("logs", [])]

    def _connect_lines(self):
        model_id = self.model.get("id") or (self.recommendation or {}).get("model", {}).get("id")
        rows = [("CODING CONNECTIONS", "brand"), ("Loopback endpoint   " + self.api.base, "strong"), ("", "")]
        if not model_id:
            return rows + [("Start a local coding model before connecting a client.", "muted")]
        secret = "YOUR_VULCARIS_API_KEY" if self.api.key else ""
        snippets = build_integration_snippets(int(self.api.base.rsplit(":", 1)[-1]), model_id, api_key=secret)
        codex = "Codex CLI (OpenAI Responses)"
        rows += [(codex, "brand"), (snippets[codex], ""), ("", "")]
        key = secret or "vulcaris-local"
        if os.name == "nt":
            model_argument = "'" + model_id.replace("'", "''") + "'"
            claude = [f"$env:ANTHROPIC_BASE_URL = '{self.api.base}'",
                      f"$env:ANTHROPIC_AUTH_TOKEN = '{key}'", f"claude --model {model_argument}"]
            shell = "PowerShell"
        else:
            claude = [f"export ANTHROPIC_BASE_URL={shlex.quote(self.api.base)}",
                      f"export ANTHROPIC_AUTH_TOKEN={shlex.quote(key)}", "claude --model " + shlex.quote(model_id)]
            shell = "shell"
        rows += [("Claude Code (Anthropic API)  ·  " + shell, "brand"), ("\n".join(claude), ""), ("", "")]
        return rows + [("Run vulcaris connect for all clients and connection checks.", "muted")]

    def render(self, width: int, height: int) -> str:
        def styled(value, style):
            return f"\x1b[{COLORS[style]}m{value}\x1b[0m" if self.color and style else value

        if width < 42 or height < 12:
            return _safe("Enlarge the terminal to at least 42 columns by 12 rows. Ctrl+C exits.")
        usable = width - 4
        online = "ATTACHED" if self.attached else "OWNED SESSION"
        network = "OFFLINE LOCK" if self.data.get("airlock", {}).get("airlock_locked") else "LOOPBACK"
        state = self.status.get("lifecycle", "connecting").upper()
        label = "DEMO" if self.status.get("backend_mode") == "demo" else state
        header = [
            styled("  [■]  Vulcaris", "brand") + styled(f"  /  TERMINAL  {__version__}", "muted"),
            "  " + styled(label, "good" if self.ready else "warn") + "   " +
            _clip(_safe(f"{online}  ·  {network}  ·  {self.model.get('name', 'No active model')}"), usable-len(label)-3),
            "  " + " ".join(styled("[" + view + "]" if i == self.view else view,
                                    "active" if i == self.view else "muted") for i, view in enumerate(VIEWS)),
            "  " + styled("─"*usable, "muted"),
        ]
        function = (self._chat_lines,self._model_lines,self._activity_lines,self._log_lines,self._connect_lines)[self.view]
        body = ["  " + styled(line, style) for text,style in function() for line in _wrap(text, usable)]
        body_height = height - 8
        fixed = body[:3] if self.view == 3 else []
        body = body[len(fixed):]
        body_height -= len(fixed)
        self.max_scroll = max(0, len(body)-body_height)
        offset = min(self.offset, self.max_scroll)
        start = self.max_scroll - offset if self.view in (0, 3) else offset
        body = body[start:start+body_height]
        body += [""]*(body_height-len(body))
        notice = self.busy or self.poll_error or self.notice
        tail = self.draft[:self.cursor]
        while _cell_width(tail) > usable-4:
            tail = tail[1:]
        draft = _clip(_safe(tail + "|" + self.draft[self.cursor:]), usable - 2)
        footer = [
            "  " + styled(_wrap(notice, usable)[0], "warn"),
            "  " + styled("─"*usable, "muted"),
            "  " + styled("› ", "brand") + draft,
            "  " + styled(_clip("Tab Views  ·  ↑/↓ Scroll  ·  /help  ·  Ctrl+C Exit", usable), "muted"),
        ]
        return "\r\n".join(header+fixed+body+footer)


def run_terminal(port: int | None, *, attach: bool, color: bool) -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("vulcaris terminal needs an interactive terminal. For simple prompts use vulcaris chat.", file=sys.stderr)
        return 2

    cfg = load_config()
    port = cfg.port if port is None else port
    if not 1 <= port <= 65535:
        print("Choose a port from 1 through 65535.", file=sys.stderr)
        return 2
    api = LocalAPI(port)
    server = engine = None
    workspace = None
    try:
        if attach:
            status = api.json("/api/status")
            if not {"backend_mode", "lifecycle", "active_model", "active_plan"} <= status.keys():
                raise ValueError("The endpoint did not return Vulcaris engine status.")
        else:
            from vulcaris.server import create_server

            try:
                server, engine = create_server(port=port)
            except OSError as exc:
                raise ValueError(
                    f"Could not start the local server on port {port}. If Vulcaris is running there, use --attach."
                ) from exc
            threading.Thread(target=server.serve_forever, daemon=True).start()

        api.key = cfg.api_key
        workspace = Workspace(api, attach, color and "NO_COLOR" not in os.environ)
        workspace.poll()
        reader = KeyReader()
        previous = None
        with _terminal():
            while True:
                for key in reader.keys():
                    if not workspace.handle(key):
                        return 0
                workspace.drain()
                size = shutil.get_terminal_size((100, 32))
                frame = workspace.render(size.columns, size.lines)
                if frame != previous:
                    sys.stdout.write("\x1b[H" + "\x1b[K\r\n".join(frame.split("\r\n")) + "\x1b[K\x1b[J")
                    sys.stdout.flush()
                    previous = frame
                time.sleep(0.05)
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError) as exc:
        print(f"Vulcaris terminal: {exc}", file=sys.stderr)
        return 1
    finally:
        if workspace:
            workspace.stop.set()
            workspace.cancel.set()
        if server:
            server.shutdown()
            server.server_close()
        if engine:
            engine.stop()
