"""A short report a first-time user can review and paste into a public GitHub issue.

It names hardware by model only and never includes file paths, user names,
chats, prompts, model file names outside the catalog, API keys or logs.
"""
import getpass
import os
from pathlib import Path
import platform
import re
import socket

from vulcaris import __version__
from vulcaris.airlock import AIRLOCK
from vulcaris.benchmark_history import engine_build
from vulcaris.models import get_model

ISSUE = "https://github.com/bryanbans/Vulcaris/issues/new?template="
FORMS = {"first-run": ISSUE + "first-run.yml", "problem": ISSUE + "problem.yml"}
_PATH = re.compile(r"""(?:[A-Za-z]:[\\/]|\\\\|/(?:Users|home|mnt|tmp|var|opt)/)[^\s"'<>|]*""")


def scrub(text):
    """Replace paths, the user name and the computer name in free text such as an error message."""
    if not text:
        return text
    text = _PATH.sub("<path>", str(text))
    for secret in {_safe(getpass.getuser), _safe(socket.gethostname), _safe(lambda: Path.home().name)}:
        if secret and len(secret) >= 3:
            text = re.sub(re.escape(secret), "<redacted>", text, flags=re.IGNORECASE)
    return text[:500]


def _safe(source):
    try:
        return source()
    except (OSError, KeyError, ImportError):
        return None


def _model_label(spec):
    if spec is None:
        return None
    return spec.id if spec.source == "catalog" and get_model(spec.id) else "an imported GGUF file"


def report(engine, kind="first-run"):
    hw = engine.hardware
    state = engine.state
    server = hw.llama_server_path
    installed = [m for m in engine.all_models() if m.local_path]
    catalog = sorted(m.id for m in installed if m.source == "catalog" and get_model(m.id))
    gpus = [f"{g.name} ({g.vram_total_gb:.0f} GiB)" for g in hw.gpus] or ["none detected"]
    lines = [
        f"Vulcaris {__version__} · {kind.replace('-', ' ')} report",
        f"Windows: {platform.release()} {platform.version()} ({platform.machine()})",
        f"CPU: {hw.cpu_name}, {hw.cpu_cores} threads",
        f"RAM: {hw.ram_total_gb:.0f} GiB",
        "GPU: " + "; ".join(gpus),
        f"Engine: {hw.gpu_backend}" + (f", build {engine_build(server) or 'unknown'}" if server and os.path.isfile(server)
                                       else ", not installed"),
        "Models installed: " + (", ".join(catalog) if catalog else "no catalog models")
        + (f" + {len(installed) - len(catalog)} other" if len(installed) > len(catalog) else ""),
        ("Running: demo mode, no engine" if getattr(state, "backend_mode", None) == "demo"
         else f"Running: {_model_label(state.active_model) or 'nothing'} ({state.lifecycle})"),
        f"Offline Lock: {'on' if AIRLOCK.locked else 'off'}",
    ]
    if state.active_plan and getattr(state, "backend_mode", None) != "demo":
        plan = state.active_plan
        lines.append(f"Plan: context {plan.recommended_context}, GPU layers {plan.gpu_layers}, cache {plan.kv_quant}")
    if state.last_error:
        lines.append(f"Last error: {scrub(state.last_error)}")
    text = "\n".join(lines)
    return {"kind": kind, "text": text, "form": FORMS.get(kind, FORMS["first-run"])}
