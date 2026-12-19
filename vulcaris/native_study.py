"""Independent native thread and batch selection followed by fresh-process paired confirmation."""
from collections import Counter
import json
import math
import multiprocessing
import random
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from statistics import median

from vulcaris import code_screen
from vulcaris.placement import NATIVE_BATCHES, batch_flags
from vulcaris.screening import (_paired_deltas, compare, fixture_digest, median_interval, run_order, runtime_digest,
                               scenarios, study_fixtures)

CONFIRM = {
    "coding": "Write a Python function for a bounded FIFO queue using collections.deque. Explain edge cases and give examples.",
    "chat": "Describe a weekend rail trip around the Swiss lakes. Include detailed stops and indoor activities.",
}


def batch_prompt(task, confirm):
    # Distinct records and tasks keep confirmation out of the search.
    start = 300 if confirm else 100
    records = "\n".join(f"record {i}: region west, count {i % 17}, status active" for i in range(start, start+83))
    instruction = CONFIRM[task] if confirm else (
        "Write Python to aggregate counts by region. Include tests, error handling and complexity."
        if task == "coding" else "Describe how to review this log for unusual count patterns in detail.")
    return records + "\n" + instruction


def _rank_rounds(trials):
    """Weight each launch once and require eligibility on every round."""
    groups = {}
    for trial in trials:
        key = (trial["threads"], tuple(trial["batch"] or ()))
        groups.setdefault(key, []).append(trial)
    ranked = []
    for group in groups.values():
        if [t["round"] for t in group] != [1, 2, 3]:
            raise ValueError("Incomplete tuning rounds.")
        if not all(t["eligible"] for t in group):
            continue
        if any(t["launch"] != group[0]["launch"] for t in group):
            raise ValueError("Native launch changed between tuning rounds.")
        values = [t["median_ms"] for t in group]
        ranked.append(dict(group[0], median_ms=median(values), round_ms=values))
    return sorted(ranked, key=lambda t: (t["median_ms"], t["threads"], tuple(t["batch"] or ())))


def _rounds(grid, seed):
    for number in range(1, 4):
        order = list(grid)
        random.Random(seed + number - 1).shuffle(order)
        for threads, batch in order:
            yield number, threads, batch


def stage(worker, settings, digest, hw, progress, task, candidate, seed, preset, expected_runtime, study,
          batch_study=False, execute_checks=False):
    from vulcaris.optimize import CHECK_NAMES, CHECKS, fingerprint, measure

    if execute_checks:
        if not batch_study or task != "coding":
            raise ValueError("Executable studies require batch tuning and coding.")
        code_screen.require_isolation()
    model = next(m for m in worker.all_models() if m.id == settings["model_id"])
    runtime = runtime_digest(hw.llama_server_path)
    if expected_runtime is not None and runtime != expected_runtime:
        raise ValueError("Runtime SHA-256 mismatch.")
    identity = dict(runtime=runtime, model=digest, settings=settings, stamp=fingerprint(hw, model),
                    tuning=preset.measurement, task=task, candidate=candidate)
    if batch_study:
        if settings["context_length"] < 2048:
            raise ValueError("Batch studies require at least 2048 context tokens.")
        identity["study"] = code_screen.STUDY if execute_checks else "native-batch-v2"
    cores = hw.cpu_physical_cores or hw.cpu_cores
    grid = sorted({max(1, cores // 2), cores, hw.cpu_cores, settings["_threads"]})
    if execute_checks:
        identity["thread_grid"] = grid
    cancel = threading.Event()
    if study:
        if identity != study["identity"]:
            raise ValueError("Study inputs changed. Start a new study.")
        return compare(worker, settings, digest, hw, cancel, progress, {}, task=task, candidate=candidate,
                       seed=seed, preset=preset, expected_runtime=runtime, native_threads=study["threads"],
                       timed_prompt=batch_prompt(task, True) if batch_study else CONFIRM[task],
                       batch_study=batch_study, execute_checks=execute_checks, native_batch=study.get("batch"))

    batches = (None, *NATIVE_BATCHES) if batch_study else (None,)
    grid = [(threads, batch) for threads in grid for batch in batches]
    if len(grid) < 2:
        raise ValueError("Need at least two distinct thread settings.")
    if execute_checks:
        schedule = _rounds(grid, seed)
    else:
        random.Random(seed).shuffle(grid)
        schedule = ((1, t, b) for t, b in grid)
    trials = []
    fixtures = tuple(zip(CHECK_NAMES[task], CHECKS[task]))
    prompt_tokens = None
    for number, threads, batch in schedule:
        start = time.monotonic()
        options = dict(settings, placement="stock", _threads=threads)
        if batch:
            options["_native_batch"] = batch
        extra = dict(timed_prompt=batch_prompt(task, False), strict_output=task == "coding") if batch_study else {}
        row = measure(worker, options, task, cancel, repeats=3, fixtures=fixtures, **extra)
        launch = row["launch"] or {}
        expected = dict(threads=str(threads), context=str(settings["context_length"]), fit="on",
                        cache_k=settings["kv_quant"], cache_v=settings["kv_quant"], retries=0)
        if batch_study:
            expected.update(batch_flags(preset.plan["llama_server_args"], batch))
        if any(launch.get(k) != v for k, v in expected.items()):
            raise ValueError("Unexpected native tuning launch.")
        replies = row["events"][2:]
        free = row["min_available_gib"]
        valid = (row["checks"] == 2 and row["ram"] is not None and free is not None and free >= 1.5
                 and len(replies) == 3 and all(e["generated"] == 80 and e["finish"] == "length"
                 and math.isfinite(e["total_ms"]) and e["total_ms"] > 0 for e in replies))
        if batch_study:
            prompt_tokens = prompt_tokens or replies[0]["prompt_tokens"]
            if prompt_tokens <= 1024 or any(e["prompt_tokens"] != prompt_tokens for e in replies):
                raise ValueError("Batch trials require equal prompts longer than 1024 tokens.")
        trials.append(dict(threads=threads, batch=batch, eligible=valid, elapsed_s=round(time.monotonic()-start, 3),
                           median_ms=median(e["total_ms"] for e in replies), launch=launch,
                           events=row["events"], min_available_gib=free))
        if execute_checks:
            trials[-1]["round"] = number
    eligible = _rank_rounds(trials) if execute_checks else [t for t in trials if t["eligible"]]
    winner = min(eligible, key=lambda t: (t["median_ms"], t["threads"])) if eligible else None
    return dict(identity=identity, trials=trials, threads=winner["threads"] if winner else None,
                batch=winner["batch"] if winner else None)


def _child(options, study, seed):
    from vulcaris.storage import load_config
    from vulcaris.community_bench import benchmark
    return benchmark(load_config(), progress=lambda _: None, comparison={}, study=study, seed=seed, **options)


def fresh(options, study, seed):
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(_child, options, study, seed).result()


def _valid_execution(event):
    if event.get("limit") != code_screen.LIMIT:
        return False
    fields = ("completed", "format_ok", "semantic_ok")
    if any(key not in event or (event[key] is not None and type(event[key]) is not bool) for key in fields):
        return False
    state = tuple(event[key] for key in fields)
    if event.get("result") == "incomplete":
        return state == (False, None, None)
    if event["finish"] != "stop" or state[0] is not True or type(state[1]) is not bool:
        return False
    expected = {"pass": (True, True), "format": (False, True), "behavior": (state[1], False),
                "timeout": (state[1], None), "unverified": (state[1], None)}
    return state[1:] == expected.get(event.get("result"))


def _diagnostics(rows):
    checks = {}
    for row in rows:
        for event in row["events"][:-1]:
            checks.setdefault(event["check"], []).append(event)
    functions = [e for name, _, _ in code_screen.TASKS for e in checks[name]]
    counts = {key: sum(e[key] is True for e in functions)
              for key in ("completed", "format_ok", "semantic_ok")}
    counts["total"] = len(functions)
    contrasts = {}
    for name, _ in code_screen.CONTRASTS:
        contrasts[name] = {"original": sum(e["passed"] for e in checks[name])}
        for variant in ("wording", "spacing", "equivalent"):
            if name + " / " + variant not in checks:
                continue
            pairs = list(zip(checks[name], checks[name + " / " + variant], strict=True))
            contrasts[name][variant] = dict(passed=sum(b["passed"] for a, b in pairs),
                                            recovered=sum(not a["passed"] and b["passed"] for a, b in pairs),
                                            lost=sum(a["passed"] and not b["passed"] for a, b in pairs))
    return dict(functions=counts, contrasts=contrasts)


def summarize(runs, planned, task):
    """One paired median per fresh process. Never drop a missed session."""
    results = dict(completed=len(runs), planned=planned, session_ms=[], timing_interval_ms=None,
                   qualified_interval_ms=None, accuracy_failures=0, conclusion="Incomplete study")
    if planned < 1 or len(runs) != planned or len({r["run_id"] for r in runs}) != planned:
        return results
    reference = {}
    schema = runs[0]["protocol"].get("study")
    executable = schema in (code_screen.STUDY, code_screen.LEGACY_STUDY)
    batch = executable or schema == "native-batch-v2"
    fixtures = study_fixtures(task) if batch else scenarios(task)
    if executable:
        protocol = runs[0]["protocol"]
        if (task != "coding" or runs[0]["workload"] != schema
                or protocol.get("execution") != "windows-appcontainer-job"
                or protocol.get("code_limit") != code_screen.LIMIT):
            results["conclusion"] = "Unverified executable protocol"
            return results
        fixtures = code_screen.study_checks(fixtures, legacy=schema == code_screen.LEGACY_STUDY)
        if protocol.get("fixtures_sha256") != fixture_digest(fixtures, batch_prompt(task, True)):
            results["conclusion"] = "Executable fixtures changed"
            return results
    expected = [name for pair in fixtures for name, _ in pair]
    count = len(fixtures[0])
    for run in runs:
        if run["outcome"] != "complete":
            return results
        for key in ("protocol", "sha256", "backend", "build", "sampling", "requested", "workload"):
            if reference.setdefault(key, run[key]) != run[key]:
                results["conclusion"] = "Study inputs changed"
                return results
        pairs = run["pairs"]
        changes = _paired_deltas(pairs, tuned=True, timing_only=True, batch=batch, count=count)
        if isinstance(changes, str):
            results["conclusion"] = changes
            return results
        accurate = True
        for arm in ("stock", "candidate"):
            launch = pairs[0][arm]["launch"]
            if batch and arm == "stock":
                selected = run["protocol"]["native_batch"]
                if (launch.get("threads") != str(run["protocol"]["native_threads"])
                        or launch.get("fit") != "on"
                        or (selected and [launch.get("batch"), launch.get("microbatch")] != list(map(str, selected)))):
                    results["conclusion"] = "Native settings changed"
                    return results
            if reference.setdefault(arm, launch) != launch:
                results["conclusion"] = "Launch changed across sessions"
                return results
            checks = [e for pair in pairs for e in pair[arm]["events"][:-1]]
            tokens = [e.get("prompt_tokens") for e in checks]
            if (not all(tokens) or reference.setdefault("check_tokens", tokens) != tokens
                    or [e["check"] for e in checks] != expected):
                results["conclusion"] = "Unmatched fixtures"
                return results
            if batch and any(e.get("passed") is not (e.get("result") == "pass") for e in checks):
                results["conclusion"] = "Inconsistent coding evidence"
                return results
            if executable:
                for pair in pairs:
                    row = pair[arm]
                    events = row["events"][:-1]
                    if (not _valid_execution(events[3])
                            or any(e.get("limit") != 32 for i, e in enumerate(events) if i != 3)
                            or row["checks"] != sum(e["passed"] for e in events)):
                        results["conclusion"] = "Inconsistent executable evidence"
                        return results
            accurate &= (all(e["passed"] and e["finish"] == "stop" for e in checks)
                         and all(pair[arm]["checks"] == count for pair in pairs))
            for pair in pairs:
                reply = pair[arm]["events"][-1]
                work = (reply["prompt_tokens"], reply["generated"], reply["finish"])
                if (reference.setdefault("work", work) != work or work[1:] != (80, "length")
                        or reply["limit"] != 80 or (batch and work[0] <= 1024)):
                    results["conclusion"] = "Inconsistent warm token work"
                    return results
        results["accuracy_failures"] += int(not accurate)
        results["session_ms"].append(round(median(changes), 3))

    values = results["session_ms"]
    for arm in ("stock", "candidate"):
        times = [median(p[arm]["events"][-1]["total_ms"] for p in run["pairs"]) for run in runs]
        results[arm] = dict(median_ms=median(times), session_ms=times,
                            passed=sum(p[arm]["checks"] for run in runs for p in run["pairs"]),
                            total=len(expected) * planned)
        if batch:
            rows = [p[arm] for run in runs for p in run["pairs"]]
            if executable:
                results[arm].update(_diagnostics(rows))
            missed = Counter((e["check"], e["result"]) for row in rows for e in row["events"][:-1]
                             if not e["passed"])
            results[arm]["misses"] = [dict(check=name, reason=reason, count=n)
                                      for (name, reason), n in sorted(missed.items())]
            for field in ("first_ms", "prefill"):
                series = [row["events"][-1].get(field) for row in rows]
                if all(v and math.isfinite(v) and v > 0 for v in series):
                    results[arm][field] = round(median(series), 2)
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
                                 else "Lower warm time for " + ("Vulcaris" if bounds[0] > 0 else "native"))
    return results


def review_batch(report):
    """Recheck selection and frozen settings before interpreting a batch study."""
    executable = (code_screen.STUDY, code_screen.LEGACY_STUDY)
    repeated = report["schema"] == code_screen.STUDY
    if (report["schema"] not in ("native-batch-v2", *executable) or report["outcome"] != "complete"
            or not 6 <= report["planned"] <= 30):
        raise ValueError("A completed batch study is required.")
    native = report["native"]
    identity = native["identity"]
    if (report["schema"] in executable or identity.get("study") in executable) and (
            report["schema"] != identity.get("study") or
            identity.get("task") != "coding"):
        raise ValueError("Executable study identity changed.")
    trials = native["trials"]
    inherited = set()
    eligible = []
    grid = set()
    tokens = set()
    for trial in trials:
        launch = trial["launch"]
        threads = trial["threads"]
        batch = tuple(trial["batch"] or ())
        grid.add((threads, batch))
        flags = launch["batch"], launch["microbatch"]
        if not batch:
            inherited.add(flags)
        if (launch["threads"] != str(threads) or launch["fit"] != "on" or launch["retries"]
                or (batch and flags != tuple(map(str, batch)))):
            raise ValueError("Native tuning flags changed.")
        checks, timed = trial["events"][:2], trial["events"][2:]
        tokens.update(e["prompt_tokens"] for e in timed)
        if not trial["eligible"]:
            continue
        if (len(timed) != 3 or not all(e["passed"] and e["finish"] == "stop" for e in checks)
                or not all(e["generated"] == e["limit"] == 80 and e["finish"] == "length" for e in timed)
                or any(not math.isfinite(e["total_ms"]) or e["total_ms"] <= 0 for e in timed)
                or not math.isfinite(trial["min_available_gib"]) or trial["min_available_gib"] < 1.5
                or trial["median_ms"] != median(e["total_ms"] for e in timed)):
            raise ValueError("Invalid native tuning evidence.")
        eligible.append(trial)
    expected = {(t, b) for t, _ in grid for b in ((), *NATIVE_BATCHES)}
    if repeated:
        planned = [(t, b) for t in identity["thread_grid"] for b in (None, *NATIVE_BATCHES)]
        actual = [(t["round"], t["threads"], tuple(t["batch"]) if t["batch"] else None) for t in trials]
        if actual != list(_rounds(planned, report["seed"])):
            raise ValueError("Tuning order or configuration changed.")
        eligible = _rank_rounds(trials)
    if (not eligible or len(tokens) != 1 or min(tokens) <= 1024 or len(inherited) != 1
            or grid != expected or len(grid) * (3 if repeated else 1) != len(trials)):
        raise ValueError("Incomplete native search.")
    eligible.sort(key=lambda t: (t["median_ms"], t["threads"]))
    winner = eligible[0]
    if (winner["threads"], winner["batch"]) != (native["threads"], native["batch"]):
        raise ValueError("Recorded native winner differs from the search.")
    for i, run in enumerate(report["sessions"], 1):
        protocol = run["protocol"]
        if (protocol.get("study") != report["schema"] or run["order_seed"] != report["seed"] + i
                or run["order"] != run_order(run["order_seed"]) or protocol["candidate"] != identity["candidate"]
                or protocol["native_threads"] != native["threads"] or protocol["native_batch"] != native["batch"]
                or protocol["runtime_sha256"] != identity["runtime"] or run["sha256"] != identity["model"]
                or run["requested"] != identity["settings"] or protocol["tuning"] != identity["tuning"]):
            raise ValueError("Confirmation does not match the selected configuration.")
        for pair in run["pairs"]:
            stock, plan = pair["stock"]["launch"], pair["candidate"]["launch"]
            if (any(stock[k] != winner["launch"][k] for k in ("threads", "batch", "microbatch", "fit", "context",
                                                               "margin_mib", "cache_k", "cache_v"))
                    or (plan["batch"], plan["microbatch"]) not in inherited
                    or plan["threads"] != str(identity["settings"]["_threads"])):
                raise ValueError("Confirmation launch differs from the selected configuration.")
    result = summarize(report["sessions"], report["planned"], identity["task"])
    if len(eligible) >= 2:
        runner = eligible[1]
        a, b = ([e["total_ms"] for e in trial["events"][2:]] for trial in (winner, runner))
        if repeated:
            a, b = winner["round_ms"], runner["round_ms"]
        result["selection"] = dict(eligible=len(eligible), runner_threads=runner["threads"],
                                   runner_batch=runner["batch"],
                                   gap_ms=round(runner["median_ms"] - winner["median_ms"], 3),
                                   ranges_overlap=max(min(a), min(b)) <= min(max(a), max(b)))
    if repeated:
        wins = [min(eligible, key=lambda t: (t["round_ms"][i], t["threads"], tuple(t["batch"] or ())))
                for i in range(3)]
        stable = len(eligible) > 1 and all(max(winner["round_ms"]) < min(t["round_ms"]) for t in eligible[1:])
        result["repeatability"] = dict(
            stable=stable, winners=[dict(threads=t["threads"], batch=t["batch"]) for t in wins],
            ranking=[{k: t[k] for k in ("threads", "batch", "median_ms", "round_ms")} for t in eligible])
        if not stable and result["qualified_interval_ms"]:
            result.update(qualified_interval_ms=None, conclusion="Native selection uncertain. Timing only.")
    return result


def run_study(options, count, seed, path, progress):
    seed = random.SystemRandom().getrandbits(32) if seed is None else seed
    schema = "native-batch-v2" if options.get("batch_study") else "native-threads-v1"
    if options.get("execute_checks"):
        schema = code_screen.STUDY
    report = dict(schema=schema, seed=seed, planned=count, sessions=[], outcome="in_progress")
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
            if schema == code_screen.STUDY:
                progress("Repeating the full native grid in three shuffled rounds.")
            progress("Selecting native settings using three timed replies per configuration...")
            study = fresh(options, {}, seed)
            report["native"] = study
            report["tuning_s"] = round(time.monotonic() - start, 3)
            checkpoint()
            if not study["threads"]:
                raise ValueError("No native setting qualified. Review the tuning trials.")
            if options.get("batch_study"):
                progress(f"Frozen native batch / microbatch: {study['batch'] or 'inherited'}")
            for i in range(count):
                progress(f"Session {i+1}/{count} with {study['threads']} native threads. Five pairs...")
                run = fresh(options, study, seed+i+1)
                report["sessions"].append(run)
                checkpoint()
                progress(f"Native {run['stock']['median_ms']} ms, Vulcaris {run['candidate']['median_ms']} ms. "
                         f"{run['verdict']}")
            report["outcome"] = "complete"
            report["summary"] = (review_batch(report) if options.get("batch_study")
                                 else summarize(report["sessions"], count, options["task"]))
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
