"""Windows-only matched prompt and allocation diagnostics. Never persist prompts or replies."""
import json
import math
import os
from pathlib import Path
import threading
import time

from vulcaris.downloader import verify_sha256
from vulcaris.engine import BenchEngine
from vulcaris.hardware import engine_hardware
from vulcaris.message_probe import MessageProbe, distribution
from vulcaris.models import get_model
from vulcaris.native_study import batch_prompt
from vulcaris.optimize import CHECKS, CHECK_NAMES, measure
from vulcaris.planner import HYBRID_BATCH_VRAM_GB, plan_execution
from vulcaris.screening import runtime_digest

ORDER = ("short", "long", "long", "short", "long", "short", "short", "long")


def _idle():
    with MessageProbe() as probe:
        time.sleep(4)
    return probe.summary()


def _workload(turn, order):
    long = batch_prompt("chat", True)
    prompts = {"short": long.splitlines()[-1], "long": long}
    samples = []
    with MessageProbe() as probe:
        for key in order:
            reply, first, rate, _, _ = turn(prompts[key], 80)
            if not reply.strip() or not all(v and math.isfinite(v) and v > 0 for v in (first, rate)):
                raise ValueError("Incomplete timing. No placement recommendation.")
            samples.append((first, rate))
    return samples, dict(messages=probe.summary())


def latency(events, order=ORDER):
    """Compare paired client and engine durations without attributing the residual to networking."""
    groups = {}
    for key in ("short", "long"):
        rows = [event for label, event in zip(order, events, strict=True) if label == key]
        counts = {e["prompt_tokens"] for e in rows}
        if (len(counts) != 1 or not all(counts) or
                any(e["generated"] != 80 or e["finish"] != "length" or e["limit"] != 80 for e in rows)):
            raise ValueError("Unmatched prompt or reply token counts.")
        if any(e.get("prompt_n", e["prompt_tokens"]) != e["prompt_tokens"] for e in rows):
            raise ValueError("Prompt processing changed. Check for cached tokens.")
        metrics = {k: distribution([e[k] for e in rows]) if all(e.get(k) for e in rows) else None
                   for k in ("first_ms", "first_data_ms", "visible_ms", "prompt_ms", "decode", "total_ms")}
        residuals = [e["first_ms"] - e["prompt_ms"] for e in rows if e.get("prompt_ms")]
        groups[key] = dict(metrics, prompt_tokens=counts.pop(),
                           residual_ms=distribution(residuals) if len(residuals) == len(rows) else None)
    if not groups["short"]["prompt_tokens"] < 1024 < groups["long"]["prompt_tokens"]:
        raise ValueError("Expected distinct short and long prompts.")
    return groups


def _plan(model, hw, constrained):
    if hw.gpu_backend != "cuda" or len(hw.gpus) != 1 or hw.gpus[0].shared_memory:
        raise ValueError("This study requires one discrete CUDA GPU with live free-memory readings.")
    free = hw.gpus[0].vram_free_gb
    if not 0 < free <= hw.gpu_vram_gb or not hw.ram_available_gb >= model.size_gb + 3:
        raise ValueError("Insufficient or unknown free memory. Close other workloads and retry.")
    base = plan_execution(model, hw, 2048, "f16")
    if base.tier_mode != "gpu_only":
        raise ValueError("Choose a dense model that fits entirely on the GPU before simulation.")
    target = base.kv_cache_gb + HYBRID_BATCH_VRAM_GB + model.size_gb * .55
    reserve = round(max(0, free - .8 - target), 3) if constrained else 0
    plan = plan_execution(model, hw, 2048, "f16", reserve_gb=reserve)
    if plan.ssd_mmap_gb or (constrained and not 0 < plan.gpu_layers < model.layers):
        raise ValueError("No safe partial placement fits this simulated budget.")
    return plan, reserve, round(target, 3) if constrained else None


def run(config, model_id, path, progress, *, reverse=False):
    if os.name != "nt":
        raise ValueError("Desktop sampling requires Windows.")
    if path.exists():
        raise ValueError("Choose a new export path.")
    spec = get_model(model_id)
    if not spec or not spec.sha256 or spec.mmproj_filename or spec.is_moe or spec.context_length < 2048 or "chat" not in spec.capabilities:
        raise ValueError("Choose an installed dense catalog text model with at least 2048 context.")
    worker = BenchEngine(config=config)
    model = next((m for m in worker.all_models() if m.id == model_id and m.local_path), None)
    if not model or not verify_sha256(Path(model.local_path), spec.sha256):
        raise ValueError("Install the verified catalog model first.")
    hw = engine_hardware(worker.hardware)
    _plan(model, hw, True)
    if not hw.llama_server_path:
        raise ValueError("Install llama-server first.")
    cores = hw.cpu_physical_cores or hw.cpu_cores
    if cores < 2:
        raise ValueError("At least two CPU cores are required.")
    order = ORDER[::-1] if reverse else ORDER
    report = dict(schema="windows-desktop-v2", reverse=reverse, model_id=model_id, sha256=spec.sha256,
                  runtime_sha256=runtime_digest(hw.llama_server_path), physical_vram_gib=hw.gpu_vram_gb,
                  context=2048, cache="f16", seed=7, temperature=0, cache_prompt=False,
                  prompt_order=order, requested_interval_ms=20, runs=[], outcome="failed")
    fixtures = tuple(zip(CHECK_NAMES["chat"], CHECKS["chat"]))
    started = time.monotonic()
    with path.open("x", encoding="utf8") as output:
        def save():
            report["elapsed_s"] = round(time.monotonic() - started, 3)
            payload = json.dumps(report, indent=2, allow_nan=False)
            output.seek(0)
            output.write(payload)
            output.truncate()
            output.flush()

        try:
            progress("Measuring idle Windows message delivery...")
            report["idle_before"] = _idle()
            reference = None
            for phase in ("baseline", "simulated", "recovery"):
                constrained = phase == "simulated"
                threads = (cores, cores // 2) if constrained else (cores // 2, cores)
                for count in (threads[::-1] if reverse else threads):
                    progress(f"{phase} | {count} threads")
                    row = dict(phase=phase, threads=count, status="incomplete")
                    report["runs"].append(row)
                    save()
                    hw = engine_hardware(worker.refresh_hardware())
                    plan, reserve, target = _plan(model, hw, constrained)
                    row.update(free_before_gib=hw.gpus[0].vram_free_gb, reserve_gib=reserve,
                               simulated_budget_gib=target, planned_gpu_layers=plan.gpu_layers)
                    settings = dict(model_id=model_id, context_length=2048, kv_quant="f16",
                                    _threads=count, placement="plan", reserve_gb=reserve)
                    data = measure(worker, settings, "chat", threading.Event(), fixtures=fixtures,
                                   workload=lambda turn: _workload(turn, order))
                    row.update({k: data[k] for k in ("launch", "events", "load_s", "messages", "layers", "tier",
                                                     "min_available_gib", "ram", "vram", "outcomes")})
                    launch = data["launch"] or {}
                    expected = dict(threads=str(count), context="2048", cache_k="f16", cache_v="f16",
                                    layers="999" if not constrained else str(plan.gpu_layers), retries=0)
                    if (any(launch.get(k) != v for k, v in expected.items()) or data["layers"] != plan.gpu_layers
                            or data["tier"] != plan.tier_mode or not data["min_available_gib"]
                            or not data["min_available_gib"] >= 1.5):
                        raise ValueError("Launch or memory changed. Inspect the incomplete export.")
                    row["latency"] = latency(data["events"][2:], order)
                    tokens = [e["prompt_tokens"] for e in data["events"]]
                    if reference is not None and reference != tokens:
                        raise ValueError("Prompt token counts changed between launches.")
                    reference = tokens
                    row["status"] = "passed" if data["checks"] == 2 else "missed"
                    progress(f"Planned GPU layers {data['layers']}/{model.layers} | "
                             f"Dispatch p95 {row['messages']['dispatch_ms']['p95']} ms | "
                             f"First token short/long {row['latency']['short']['first_ms']['p50']} / "
                             f"{row['latency']['long']['first_ms']['p50']} ms | {row['status']}")
                    for key, timing in row["latency"].items():
                        if timing["prompt_ms"]:
                            progress(f"  {key} | Median server prompt {timing['prompt_ms']['p50']} ms | "
                                     f"Median residual {timing['residual_ms']['p50']} ms")
                    save()
            report["idle_after"] = _idle()
            for phase in ("baseline", "simulated", "recovery"):
                phase_runs = [r for r in report["runs"] if r["phase"] == phase]
                if phase_runs[0]["layers"] != phase_runs[1]["layers"]:
                    raise ValueError("Placement changed within a matched phase.")
            passed = all(r["status"] == "passed" for r in report["runs"])
            for label in ("idle_before", "idle_after"):
                progress(f"{label} | Dispatch p95 {report[label]['dispatch_ms']['p95']} ms")
            report.update(outcome="complete", conclusion="Diagnostic only. " + (
                "Both checks passed on every launch." if passed else "Accuracy missed. No speed recommendation."))
        except KeyboardInterrupt:
            report["outcome"] = "cancelled"
            raise
        except Exception as exc:
            report["error_type"] = type(exc).__name__
            raise
        finally:
            save()
    return report
