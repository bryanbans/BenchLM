"""Reproducible local benchmark runner & redacted diagnostics bundle generator."""

from __future__ import annotations

import json
import time
from typing import Any

from benchlm import __version__
from benchlm.engine import BenchEngine


def run_benchmark(engine: BenchEngine, model_id: str | None = None) -> dict[str, Any]:
    """Run a deterministic 2-turn local benchmark (cold prompt + warm follow-up) with provenance."""
    if model_id:
        engine.launch(model_id)
    elif not engine.state.active_model:
        engine.launch(engine.config.default_model)

    active_id = engine.state.active_model.id if engine.state.active_model else "unknown"
    prompts = [
        ("cold_short", "Write a Python function to check if a string is a palindrome."),
        ("warm_followup", "Now add type hints and a docstring to that function."),
    ]
    history: list[dict[str, str]] = []
    runs: list[dict[str, Any]] = []

    for label, text in prompts:
        history.append({"role": "user", "content": text})
        t0 = time.perf_counter()
        first_tok_ms: float | None = None
        chunks: list[str] = []

        for raw in engine.stream_chat_completions({"model": active_id, "messages": history, "stream": True}):
            line = raw.decode("utf-8", errors="ignore").strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            try:
                obj = json.loads(line[5:].strip())
                piece = obj["choices"][0]["delta"].get("content", "")
                if piece:
                    if first_tok_ms is None:
                        first_tok_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                    chunks.append(piece)
            except (ValueError, KeyError, IndexError):
                pass

        elapsed_s = max(0.001, time.perf_counter() - t0)
        reply = "".join(chunks)
        approx_tokens = max(1, len(reply.split()))
        history.append({"role": "assistant", "content": reply})

        runs.append(
            {
                "workload": label,
                "ttft_ms": first_tok_ms or round(elapsed_s * 1000.0, 1),
                "total_ms": round(elapsed_s * 1000.0, 1),
                "approx_output_tokens": approx_tokens,
                "approx_tok_per_sec": round(approx_tokens / elapsed_s, 1),
            }
        )

    return {
        "schema_version": "1.0.0",
        "benchlm_version": __version__,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "backend_mode": engine.state.backend_mode,
        "hardware": engine.hardware.to_dict(),
        "model": engine.state.active_model.to_dict() if engine.state.active_model else None,
        "plan": engine.state.active_plan.to_dict() if engine.state.active_plan else None,
        "runs": runs,
    }


def build_redacted_diagnostics(engine: BenchEngine) -> dict[str, Any]:
    """Generate a support/diagnostics bundle with credentials and sensitive values redacted."""
    cfg = engine.config.to_dict()
    if cfg.get("api_key"):
        cfg["api_key"] = "***REDACTED***"

    return {
        "schema_version": "1.0.0",
        "benchlm_version": __version__,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hardware": engine.hardware.to_dict(),
        "config": cfg,
        "status": {
            "backend_mode": engine.state.backend_mode,
            "active_model_id": engine.state.active_model.id if engine.state.active_model else None,
            "active_plan": engine.state.active_plan.to_dict() if engine.state.active_plan else None,
            "uptime_seconds": engine.status()["uptime_seconds"],
        },
        "api_activity": engine.api_activity.snapshot(),
        "recent_logs": engine.logs()[-30:],
    }
