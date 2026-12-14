"""Independent native thread selection followed by fresh-process paired confirmation."""
import json
import math
import multiprocessing
import random
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from statistics import median

from benchlm.screening import _paired_deltas, compare, median_interval, runtime_digest, scenarios

CONFIRM = {
    "coding": "Write a Python function for a bounded FIFO queue using collections.deque. Explain edge cases and give examples.",
    "chat": "Describe a weekend rail trip around the Swiss lakes. Include detailed stops and indoor activities.",
}


def stage(worker, settings, digest, hw, progress, task, candidate, seed, preset, expected_runtime, study):
    from benchlm.optimize import CHECK_NAMES, CHECKS, fingerprint, measure

    model = next(m for m in worker.all_models() if m.id == settings["model_id"])
    runtime = runtime_digest(hw.llama_server_path)
    if expected_runtime is not None and runtime != expected_runtime:
        raise ValueError("Runtime SHA-256 mismatch.")
    identity = dict(runtime=runtime, model=digest, settings=settings, stamp=fingerprint(hw, model),
                    tuning=preset.measurement, task=task, candidate=candidate)
    cancel = threading.Event()
    if study:
        if identity != study["identity"]:
            raise ValueError("Study inputs changed. Start a new study.")
        return compare(worker, settings, digest, hw, cancel, progress, {}, task=task, candidate=candidate,
                       seed=seed, preset=preset, expected_runtime=runtime, native_threads=study["threads"],
                       timed_prompt=CONFIRM[task])

    cores = hw.cpu_physical_cores or hw.cpu_cores
    grid = sorted({max(1, cores // 2), cores, hw.cpu_cores, settings["_threads"]})
    if len(grid) < 2:
        raise ValueError("Need at least two distinct thread settings.")
    random.Random(seed).shuffle(grid)
    trials = []
    fixtures = tuple(zip(CHECK_NAMES[task], CHECKS[task]))
    for threads in grid:
        start = time.monotonic()
        row = measure(worker, dict(settings, placement="stock", _threads=threads), task,
                      cancel, repeats=3, fixtures=fixtures)
        launch = row["launch"] or {}
        expected = dict(threads=str(threads), context=str(settings["context_length"]), fit="on",
                        cache_k=settings["kv_quant"], cache_v=settings["kv_quant"], retries=0)
        if any(launch.get(k) != v for k, v in expected.items()):
            raise ValueError("Unexpected native tuning launch.")
        replies = row["events"][2:]
        free = row["min_available_gib"]
        valid = (row["checks"] == 2 and row["ram"] is not None and free is not None and free >= 1.5
                 and len(replies) == 3 and all(e["generated"] == 80 and e["finish"] == "length"
                 and math.isfinite(e["total_ms"]) and e["total_ms"] > 0 for e in replies))
        trials.append(dict(threads=threads, eligible=valid, elapsed_s=round(time.monotonic()-start, 3),
                           median_ms=median(e["total_ms"] for e in replies), launch=launch,
                           events=row["events"], min_available_gib=free))
    eligible = [t for t in trials if t["eligible"]]
    winner = min(eligible, key=lambda t: (t["median_ms"], t["threads"])) if eligible else None
    return dict(identity=identity, trials=trials, threads=winner["threads"] if winner else None)


def _child(options, study, seed):
    from benchlm.storage import load_config
    from benchlm.community_bench import benchmark
    return benchmark(load_config(), progress=lambda _: None, comparison={}, study=study, seed=seed, **options)


def fresh(options, study, seed):
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(_child, options, study, seed).result()


def summarize(runs, planned, task):
    """One paired median per fresh process. Never drop a missed session."""
    results = dict(completed=len(runs), planned=planned, session_ms=[], timing_interval_ms=None,
                   qualified_interval_ms=None, accuracy_failures=0, conclusion="Incomplete study")
    if planned < 1 or len(runs) != planned or len({r["run_id"] for r in runs}) != planned:
        return results
    reference = {}
    expected = [name for pair in scenarios(task) for name, _ in pair]
    for run in runs:
        if run["outcome"] != "complete":
            return results
        for key in ("protocol", "sha256", "backend", "build", "sampling", "requested", "workload"):
            if reference.setdefault(key, run[key]) != run[key]:
                results["conclusion"] = "Study inputs changed"
                return results
        pairs = run["pairs"]
        changes = _paired_deltas(pairs, tuned=True, timing_only=True)
        if isinstance(changes, str):
            results["conclusion"] = changes
            return results
        accurate = True
        for arm in ("stock", "candidate"):
            launch = pairs[0][arm]["launch"]
            if reference.setdefault(arm, launch) != launch:
                results["conclusion"] = "Launch changed across sessions"
                return results
            checks = [e for pair in pairs for e in pair[arm]["events"][:2]]
            tokens = [e.get("prompt_tokens") for e in checks]
            if (not all(tokens) or reference.setdefault("check_tokens", tokens) != tokens
                    or [e["check"] for e in checks] != expected):
                results["conclusion"] = "Unmatched fixtures"
                return results
            accurate &= (all(e["passed"] and e["finish"] == "stop" for e in checks)
                         and all(pair[arm]["checks"] == 2 for pair in pairs))
            for pair in pairs:
                reply = pair[arm]["events"][-1]
                work = (reply["prompt_tokens"], reply["generated"], reply["finish"])
                if (reference.setdefault("work", work) != work or work[1:] != (80, "length")
                        or reply["limit"] != 80):
                    results["conclusion"] = "Inconsistent warm token work"
                    return results
        results["accuracy_failures"] += int(not accurate)
        results["session_ms"].append(round(median(changes), 3))

    values = results["session_ms"]
    for arm in ("stock", "candidate"):
        times = [median(p[arm]["events"][-1]["total_ms"] for p in run["pairs"]) for run in runs]
        results[arm] = dict(median_ms=median(times), session_ms=times,
                            passed=sum(p[arm]["checks"] for run in runs for p in run["pairs"]),
                            total=10 * planned)
    center = median(values)
    bounds = median_interval(values)
    results.update(median_ms=round(center, 3), mad_ms=round(median(abs(x-center) for x in values), 3),
                   timing_interval_ms=bounds)
    if results["accuracy_failures"]:
        results["conclusion"] = "Accuracy checks missed. Timing only, no recommendation."
    elif not bounds:
        results["conclusion"] = "Too few sessions"
    else:
        results["qualified_interval_ms"] = bounds
        results["conclusion"] = ("Interval includes zero. Inconclusive." if bounds[0] <= 0 <= bounds[1]
                                 else "Lower warm time for " + ("BenchLM" if bounds[0] > 0 else "native"))
    return results


def run_study(options, count, seed, path, progress):
    seed = random.SystemRandom().getrandbits(32) if seed is None else seed
    report = dict(schema="native-threads-v1", seed=seed, planned=count, sessions=[], outcome="in_progress")
    start = time.monotonic()
    with path.open("x", encoding="utf8") as out:
        def checkpoint():
            snapshot = dict(report, elapsed_s=round(time.monotonic() - start, 3))
            if "native" in snapshot:
                native = snapshot["native"]
                snapshot["native"] = dict(native, identity={k: v for k, v in native["identity"].items()
                                                            if k != "stamp"})
            payload = json.dumps(snapshot, allow_nan=False, indent=2)
            out.seek(0)
            out.write(payload)
            out.truncate()
            out.flush()
            return snapshot

        try:
            progress("Selecting native threads using three timed replies per setting...")
            study = fresh(options, {}, seed)
            report["native"] = study
            report["tuning_s"] = round(time.monotonic() - start, 3)
            checkpoint()
            if not study["threads"]:
                raise ValueError("No native setting qualified. Review the tuning trials.")
            for i in range(count):
                progress(f"Session {i+1}/{count} with {study['threads']} native threads. Five pairs...")
                run = fresh(options, study, seed+i+1)
                report["sessions"].append(run)
                checkpoint()
                progress(f"Native {run['stock']['median_ms']} ms, BenchLM {run['candidate']['median_ms']} ms. "
                         f"{run['verdict']}")
            report["summary"] = summarize(report["sessions"], count, options["task"])
            report["outcome"] = "complete"
        except Exception as exc:
            report["outcome"] = "failed"
            report["error_type"] = type(exc).__name__
            raise
        except KeyboardInterrupt:
            report["outcome"] = "cancelled"
            raise
        finally:
            saved = checkpoint()
    return saved
