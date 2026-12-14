"""Local paired placement screening. Never persist prompts, paths or model output."""
import math
import random
import time
import uuid
from statistics import median

from benchlm.benchmark_history import engine_build


def launch_view(state):
    args = getattr(getattr(state, "process", None), "args", None)
    if not isinstance(args, (list, tuple)):
        return None
    flags = {"context": "-c", "threads": "-t", "layers": "-ngl", "cache_k": "--cache-type-k",
             "cache_v": "--cache-type-v", "attention": "-fa", "batch": "-b", "microbatch": "-ub",
             "fit": "--fit", "margin_mib": "--fit-target", "experts": "-ot"}
    return {**{key: args[args.index(flag) + 1] if flag in args else None for key, flag in flags.items()},
            "observed_layers": vars(state.process).get("observed_layers"),
            "jinja": "--jinja" in args, "retries": state.oom_retries}


def decision(pairs):
    if len(pairs) != 5 or any(set(pair) != {"stock", "candidate"} for pair in pairs):
        return "Incomplete screening"
    differences = []
    reference = {}
    common = ("context", "threads", "cache_k", "cache_v", "jinja", "attention", "batch", "microbatch")
    for pair in pairs:
        a, b = pair["stock"], pair["candidate"]
        for arm, row in pair.items():
            if row.get("failed") or len(row.get("events", [])) != 3:
                return "Incomplete screening"
            if row.get("checks") != 2:
                return "Accuracy check missed"
            if not row.get("ram") or not row.get("launch") or row["launch"].get("retries") != 0:
                return "Unverified launch or memory"
            if reference.setdefault(arm, row["launch"]) != row["launch"]:
                return "Placement changed between pairs"
        if any(a["launch"].get(k) != b["launch"].get(k) for k in common):
            return "Unmatched launch settings"
        x, y = a["events"][-1], b["events"][-1]
        if any(not x.get(k) or x[k] != y.get(k) for k in ("limit", "prompt_tokens", "generated", "finish")):
            return "Unmatched token work"
        if not all(t and math.isfinite(t) and t > 0 for t in (x.get("total_ms"), y.get("total_ms"))):
            return "Missing timing"
        differences.append(x["total_ms"] - y["total_ms"])
    if min(differences) > 0:
        return "Candidate finished sooner in all five pairs"
    if max(differences) < 0:
        return "Stock finished sooner in all five pairs"
    return "Inconclusive · tied or mixed pairs"


def compare(worker, settings, digest, hw, cancel, progress, report):
    from benchlm.optimize import measure
    from benchlm.placement import load_results

    worker.screen_placements = load_results()
    pairs = []
    report.update(schema=1, recorded=int(time.time()), run_id=uuid.uuid4().hex, workload="chat-placement-v1", sha256=digest,
                  requested=settings.copy(), build=engine_build(hw.llama_server_path), backend=hw.gpu_backend,
                  sampling=dict(temperature=0, seed=7, enable_thinking=False, cache_prompt=False),
                  pairs=pairs, outcome="failed")
    try:
        for i in range(5):
            pair = {}
            pairs.append(pair)
            order = ["stock", "candidate"]
            random.SystemRandom().shuffle(order)
            for arm in order:
                if cancel.is_set():
                    raise InterruptedError()
                mode = "stock" if arm == "stock" else worker.placement_mode()
                progress(f"Pair {i+1} of 5 · {arm} ({mode})")
                start = time.monotonic()
                try:
                    row = measure(worker, dict(settings, placement=mode), "chat", cancel, repeats=1)
                except Exception:
                    pair[arm] = dict(elapsed_s=round(time.monotonic() - start, 3), failed=True)
                    raise
                pair[arm] = {k: row[k] for k in ("events", "launch", "load_s", "checks", "ram", "vram", "outcomes")}
                pair[arm]["mode"] = mode
                launch = row["launch"] or {}
                expected = dict(context=str(settings["context_length"]), threads=str(settings["_threads"]),
                                cache_k=settings["kv_quant"], cache_v=settings["kv_quant"])
                if any(launch.get(k) != v for k, v in expected.items()) or (
                        arm == "stock" and launch.get("fit") != "on"):
                    raise ValueError("Launch changed during screening. Check memory and retry.")
        if cancel.is_set():
            raise InterruptedError()
        report["verdict"] = decision(pairs)
        for arm in ("stock", "candidate"):
            rows = [p[arm] for p in pairs]
            times = [r["events"][-1]["total_ms"] for r in rows]
            replies = [r["events"][-1] for r in rows]
            visible = [r["visible_ms"] for r in replies]
            report[arm] = dict(visible_ms=median(visible) if all(visible) else None,
                               decode=median(r["decode"] for r in replies),
                               median_ms=median(times), low_ms=min(times), high_ms=max(times),
                               passed=sum(r["checks"] for r in rows),
                               ram=max((r["ram"] for r in rows if r["ram"]), default=None),
                               vram=max((r["vram"] for r in rows if r["vram"]), default=None))
        report["outcome"] = "complete"
        return report
    except InterruptedError:
        report["outcome"] = "cancelled"
        raise
