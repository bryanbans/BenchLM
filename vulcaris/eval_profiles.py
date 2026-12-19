"""Compare cache presets on the same model, context, and coding workflows."""

from __future__ import annotations

from pathlib import Path
from statistics import median
from typing import Any, Callable

from vulcaris.engine import BenchEngine
from vulcaris.eval_coding import _save_eval, run_coding_eval
from vulcaris.profiles import now_utc_iso
from vulcaris.runtime_profiles import RUNTIME_PROFILES
from vulcaris.tool_suite import run_tool_suite
from vulcaris.verify_tools import verify_external_coding_workflows


def compare_runtime_profiles(
    engine: BenchEngine,
    model_id: str,
    root_url: str,
    *,
    context_length: int,
    reserve_gb: float = 0,
    evals_root: Path | None = None,
    on_progress: Callable[[str, dict[str, Any]], None] | None = None,
    tool_repeats: int = 3,
) -> dict[str, Any]:
    model = engine.resolve_model(model_id)
    if not model.local_path or not engine.hardware.llama_server_path:
        raise ValueError("Install a local engine and model before comparing profiles.")
    if not 256 <= context_length <= model.context_length or not 0 <= reserve_gb <= 1024:
        raise ValueError("Choose a supported context window and GPU memory reserve.")
    previous = engine.state
    rows: list[dict[str, Any]] = []
    try:
        for profile, requested_kv in RUNTIME_PROFILES.items():
            def progress(event: dict[str, Any]) -> None:
                if on_progress:
                    on_progress(profile, event)

            coding, _ = run_coding_eval(
                engine, model.id, context_length=context_length, max_turns=2,
                reserve_gb=reserve_gb, runtime_profile=profile,
                evals_root=evals_root, on_progress=progress,
            )
            plan = coding.get("plan") or {}
            tools: dict[str, Any] = {}
            tools_error = None
            tool_suite: dict[str, Any] | None = None
            if coding["backend_mode"] == "llama-server" and coding["status"] != "startup_failed":
                progress({"phase": "tool_calls"})
                try:
                    tools = verify_external_coding_workflows(
                        root_url, model.id, engine.config.api_key, roundtrips_only=True,
                    )
                except (OSError, ValueError, KeyError, IndexError) as exc:
                    tools_error = str(exc)
                if not tools_error and tool_repeats > 0:
                    suite = run_tool_suite(
                        root_url, model.id, engine.config.api_key, repeats=tool_repeats,
                        on_progress=lambda e: progress({"phase": "tool_calls", "tool_task_index": e["task_index"] + 1,
                                                        "tool_tasks_total": e["tasks_total"], "tool_run": e["run"],
                                                        "tool_repeats": e["repeats"]}),
                    )
                    tool_suite = {key: suite[key] for key in (
                        "suite_version", "repeats", "runs_passed", "runs_total", "pass_rate", "greedy_passed",
                        "tasks_total", "tasks_always_passed", "tasks_ungraded", "elapsed_ms")}
                    tool_suite["tasks"] = [{"id": t["id"], "title": t["title"], "protocol": t["protocol"],
                                            "passes": t["passes"], "runs": t["graded"]} for t in suite["tasks"]]
            checks = tools.get("checks", [])
            decode_rates = [
                rate for task in coding["tasks"] for turn in task["turns"]
                if (rate := turn.get("tok_per_sec")) is not None
            ]
            rows.append({
                "profile": profile,
                "requested_kv": requested_kv,
                "kv_quant": plan.get("kv_quant"),
                "context_length": plan.get("recommended_context"),
                "placement": plan.get("fit_label"),
                "coding_status": coding["status"],
                "grading_available": coding["execution_available"],
                "tasks_passed": coding["tasks_passed"],
                "tasks_total": coding["tasks_total"],
                "tasks": [
                    {"id": task["task_id"], "title": task["title"], "passed": task["passed"]}
                    for task in coding["tasks"]
                ],
                "median_decode_tps": round(median(decode_rates), 1) if decode_rates else None,
                "coding_ms": coding["work_ms"] if coding["status"] != "startup_failed" else None,
                "peak_vram_gb": coding["peak_vram_gb"],
                "tool_checks": checks,
                "tools_ms": (round(tools["total_elapsed_ms"] + (tool_suite or {}).get("elapsed_ms", 0), 1)
                             if tools.get("total_elapsed_ms") is not None else None),
                "tools_error": tools_error,
                "tool_suite": tool_suite,
            })
    finally:
        engine.stop()
        if previous.active_model and previous.active_plan:
            engine.launch(
                previous.active_model.id, gguf_path=previous.gguf_path,
                mmproj_path=previous.mmproj_path, context_length=previous.active_plan.recommended_context,
                kv_quant=previous.active_plan.kv_quant, runtime_profile=previous.runtime_profile,
                reserve_gb=previous.active_plan.reserve_gb, gpu_offload=previous.active_plan.gpu_layers > 0,
            )

    report = {
        "kind": "runtime_profile_comparison",
        "schema_version": "1.0.0",
        "recorded_at_utc": now_utc_iso(),
        "model_id": model.id,
        "model_name": model.name,
        "quantization": model.quantization,
        "context_length": context_length,
        "reserve_gb": reserve_gb,
        "gpu_name": engine.hardware.gpu_name,
        "profiles": rows,
    }
    _save_eval(report, evals_root)
    return report
