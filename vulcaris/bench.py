"""Reproducible local benchmark runner & redacted diagnostics bundle generator."""

from __future__ import annotations

import json
import time
from typing import Any

from vulcaris import __version__
from vulcaris.engine import BenchEngine


def run_benchmark(engine: BenchEngine, model_id: str | None = None, *, require_live: bool = False) -> dict[str, Any]:
    """Run a deterministic 2-turn local benchmark (cold prompt + warm follow-up) with provenance."""
    if model_id:
        engine.launch(model_id)
    elif not engine.state.active_model:
        engine.launch(engine.config.default_model)

    deadline = time.monotonic() + 240
    while engine.state.lifecycle == "loading" and time.monotonic() < deadline:
        time.sleep(0.1)
    live = engine.state.backend_mode == "llama-server"
    if require_live and not live:
        raise RuntimeError("Install a model and llama-server before benchmarking.")
    if live and (engine.state.lifecycle != "ready" or not engine.state.active_model):
        raise RuntimeError(engine.state.last_error or "Model did not become ready for benchmarking.")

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

        count = None
        finished = done = False
        payload = {"model": active_id, "messages": history, "stream": True,
                   "temperature": 0, "seed": 42, "max_tokens": 1024,
                   "chat_template_kwargs": {"enable_thinking": False},
                   "stream_options": {"include_usage": True}}
        for raw in engine.stream_chat_completions(payload):
            line = raw.decode("utf-8").strip()
            if not line.startswith("data:"):
                continue
            event = line[5:].strip()
            if event == "[DONE]":
                done = True
                continue
            obj = json.loads(event)
            if obj.get("error") or str(obj.get("id", "")).startswith(("vulcaris-msg-", "benchlm-msg-")):
                raise RuntimeError("Inference failed during benchmark. No timing published.")
            usage = obj.get("usage") or {}
            count = usage.get("completion_tokens") or (obj.get("timings") or {}).get("predicted_n") or count
            for choice in obj.get("choices", []):
                finished |= choice.get("finish_reason") == "stop"
                delta = choice.get("delta") or {}
                piece = delta.get("content") or ""
                if first_tok_ms is None and (piece or delta.get("reasoning_content")):
                    first_tok_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                if piece:
                    chunks.append(piece)

        elapsed_s = max(0.001, time.perf_counter() - t0)
        reply = "".join(chunks)
        if live and not (done and finished and reply.strip() and type(count) is int and count > 0):
            raise RuntimeError("Incomplete generation or missing token count. No timing published.")
        approx_tokens = count if live else max(1, len(reply.split()))
        history.append({"role": "assistant", "content": reply})

        runs.append(
            {
                "workload": label,
                "ttft_ms": first_tok_ms or round(elapsed_s * 1000.0, 1),
                "total_ms": round(elapsed_s * 1000.0, 1),
                "completion_tokens": count if live else None,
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
