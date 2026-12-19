"""Local paired placement screening. Never persist prompts, paths or model output."""
import hashlib
import json
from pathlib import Path
import math
import random
import re
import time
import uuid
from statistics import median

from vulcaris.benchmark_history import engine_build


WORKLOAD = "chat-placement-v2"


CODING = "coding-placement-v1"


def runtime_digest(binary):
    """Fingerprint the server and adjacent llama/ggml libraries without exporting paths."""
    if not binary:
        return None
    path = Path(binary)
    files = sorted(p for p in path.parent.iterdir() if p.is_file()
                   and p.name.startswith(("llama", "ggml", "libllama", "libggml"))
                   and (p.suffix in (".dll", ".dylib", ".so") or ".so." in p.name))
    digest = hashlib.sha256()
    for entry in [path, *files]:
        content = hashlib.sha256()
        with entry.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                content.update(block)
        digest.update(entry.name.encode() + b"\0" + content.digest())
    return digest.hexdigest()


def fixture_digest(fixtures, prompt):
    return hashlib.sha256(json.dumps([fixtures, prompt, 32, 80]).encode()).hexdigest()


def run_order(seed):
    rng = random.Random(seed)
    first = ["stock", "candidate"] * 2 + [rng.choice(("stock", "candidate"))]
    rng.shuffle(first)
    return [[a, "candidate" if a == "stock" else "stock"] for a in first]


def scenarios(task="chat"):
    """Keep the original controls together. The remaining pairs are held out from tuning."""
    from vulcaris.optimize import CHECK_NAMES, CHECKS

    if task == "coding":
        def check(name, expression, answer):
            return name, (f"Python 3: print({expression}). Return only the printed output.", answer)

        return (
            (check("Floor division", "-7 // 3", "-3"), check("Remainder", "17 % 5", "2")),
            (check("Set size", "len(set([4, 4, 2]))", "2"), check("Last item", "[7, 3, 9][-1]", "9")),
            (check("Dictionary fallback", "{}.get('x', 42)", "42"), check("Bit shift", "3 << 2", "12")),
            (check("Replace once", "'aba'.replace('a', 'x', 1)", "xba"), check("Count", "'banana'.count('an')", "2")),
            (check("Sort", "sorted([8, 1, 5])[1]", "5"), check("Precedence", "2 + 3 ** 2", "11")),
        )
    return (
        tuple(zip(CHECK_NAMES["chat"], CHECKS["chat"])),
        (("Ferry manifest", ("Ferry A carries 6 bikes. Ferry B carries 9. Which carries more? Reply only A or B.", "b")),
         ("Spare seats", ("A ferry has 24 seats. 17 are occupied. How many are empty? Only digits.", "7"))),
        (("Sensor lookup", ('Read {"north":18,"south":31}. Return only the south reading in digits.', "31")),
         ("Alert rule", ("If temperature exceeds 30, output HOT. Otherwise output OK. Temperature is 30. One word.", "ok"))),
        (("Log order", ("Which event was earlier today: dock at 09:42 or lift at 09:14? Only output dock or lift.", "lift")),
         ("Elapsed time", ("A scan starts at 08:55 and ends at 09:07 the same day. Minutes elapsed? Only digits.", "12"))),
        (("Parcel filter", ("Parcel red weighs 4 kg, blue 8 kg, green 2 kg. Which exceeds 5 kg? Only the color.", "blue")),
         ("Route code", ("Join AX and 42 with one hyphen. Return the code alone.", "ax-42"))),
    )


def coding_result(response, expected, finish):
    """Require literal output. Diagnose wrappers without executing or retaining text."""
    if finish != "stop":
        return "truncated" if finish == "length" else "incomplete"
    text = response.strip()
    if text == expected:
        return "pass"
    if text in (repr(expected), '"' + expected + '"', chr(96) + expected + chr(96),
                chr(96)*3 + "\n" + expected + "\n" + chr(96)*3):
        return "wrapped"
    if text.casefold() == expected.casefold():
        return "case_mismatch"
    if re.search(r"(?<![\w.-])" + re.escape(expected) + r"(?![\w.-])", text):
        return "extra_text"
    return "mismatch"


def study_fixtures(task):
    base = scenarios(task)
    if task != "coding":
        return base
    extra = (
        ("Shared list", "a = [1]; b = a; b.append(2); print(len(a))", "2"),
        ("Stable sort", "print(sorted(['Z', 'Alpha', 'B'], key=len)[1])", "B"),
        ("Negative index", "print('BenchLM'[-3:])", "hLM"),
        ("Iterator state", "it = iter([2, 4, 8]); next(it); print(sum(it))", "12"),
        ("Default argument", "def f(x, n=3):\n    return x * n\nprint(f('Ab', 2))", "AbAb"),
    )
    return tuple(pair + ((name, ("Python 3. Return only the printed output.\n" + code, answer)),)
                 for pair, (name, code, answer) in zip(base, extra))


def check_result(response, expected, finish):
    """Diagnose format misses without accepting a substring as a correct answer."""
    if finish == "length":
        return "truncated"
    if finish != "stop":
        return "incomplete"
    text = response.strip(" \n\t.'\"`").lower()
    if text == expected:
        return "pass"
    # An expected suffix can also occur in an incorrect statement. Keep the miss.
    if re.search(r"(?<![\w.-])" + re.escape(expected) + r"[*]*$", text):
        return "extra_text"
    return "mismatch"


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


def _paired_deltas(pairs, *, tuned=False, timing_only=False, batch=False, count=2):
    if len(pairs) != 5 or any(set(pair) != {"stock", "candidate"} for pair in pairs):
        return "Incomplete screening"
    differences = []
    reference = {}
    common = ("context", "threads", "cache_k", "cache_v", "jinja", "attention", "batch", "microbatch")
    if tuned:
        common = tuple(k for k in common if k != "threads")
    if batch:
        common = tuple(k for k in common if k not in ("batch", "microbatch"))
    for pair in pairs:
        a, b = pair["stock"], pair["candidate"]
        for arm, row in pair.items():
            if row.get("failed") or len(row.get("events", [])) != count + 1:
                return "Incomplete screening"
            if not timing_only and row.get("checks") != count:
                return "Accuracy check missed"
            if not row.get("ram") or not row.get("launch") or row["launch"].get("retries") != 0:
                return "Unverified launch or memory"
            if "min_available_gib" in row:
                free = row["min_available_gib"]
                if free is None or not math.isfinite(free) or free < 1.5:
                    return "Desktop RAM reserve unverified or below 1.5 GiB"
            if reference.setdefault(arm, row["launch"]) != row["launch"]:
                return "Placement changed between pairs"
        if any(a["launch"].get(k) != b["launch"].get(k) for k in common):
            return "Unmatched launch settings"
        for x, y in zip(a["events"][:-1], b["events"][:-1]):
            if x.get("check") != y.get("check") or x.get("prompt_tokens") != y.get("prompt_tokens"):
                return "Unmatched checks"
        x, y = a["events"][-1], b["events"][-1]
        if any(not x.get(k) or x[k] != y.get(k) for k in ("limit", "prompt_tokens", "generated", "finish")):
            return "Unmatched token work"
        if not all(t and math.isfinite(t) and t > 0 for t in (x.get("total_ms"), y.get("total_ms"))):
            return "Missing timing"
        differences.append(x["total_ms"] - y["total_ms"])
    return differences


def decision(pairs, *, tuned=False, batch=False, count=2):
    differences = _paired_deltas(pairs, tuned=tuned, batch=batch, count=count)
    if isinstance(differences, str):
        return differences
    if min(differences) > 0:
        return "Candidate finished sooner in all five pairs"
    if max(differences) < 0:
        return "Stock finished sooner in all five pairs"
    return "Inconclusive · tied or mixed pairs"


def median_interval(values):
    """Two-sided distribution-free 95% median interval for independent sessions."""
    ordered = sorted(values)
    n = len(ordered)
    tail = 0
    for k in range(n // 2 + 1):
        tail += math.comb(n, k)
        # Each tail may contain at most 2.5% of the Binomial(n, 0.5) mass.
        if 40 * tail > 2**n:
            return [ordered[k-1], ordered[-k]] if k else None


def session_summary(latest, records):
    """Use one median per Studio session. Never pool different placement settings."""
    fields = ("schema", "workload", "sha256", "requested", "build", "backend", "sampling", "stamp")
    if latest.get("workload") not in (WORKLOAD, CODING) or not all(latest.get(k) for k in fields):
        return None
    groups = {}
    incomplete = invalid = 0
    arms = ("stock", "candidate")
    first = latest["pairs"][0]
    expected = [name for pair in scenarios("coding" if latest["workload"] == CODING else "chat") for name, _ in pair]
    for run in records:
        if (run.get("protocol") != latest.get("protocol") or any(run.get(k) != latest[k] for k in fields)
                or not run.get("session")):
            continue
        if run.get("outcome") != "complete":
            incomplete += 1
            continue
        pairs = run["pairs"]
        if any(pair[a]["launch"] != pairs[0][a]["launch"] for pair in pairs for a in arms):
            invalid += 1
            continue
        if any(pair[a]["launch"] != first[a]["launch"] or pair[a]["mode"] != first[a]["mode"]
               for pair in pairs for a in arms):
            continue
        checks = [e for pair in pairs for e in pair["stock"]["events"][:2]]
        if ([e.get("check") for e in checks] != expected
                or any(not e.get("passed") or e.get("finish") != "stop" or not e.get("prompt_tokens")
                       for pair in pairs for arm in arms for e in pair[arm]["events"][:2])):
            invalid += 1
            continue
        deltas = _paired_deltas(pairs)
        if isinstance(deltas, str):
            invalid += 1
            continue
        groups.setdefault(run["session"], []).append(median(deltas))
    values = [round(median(v), 3) for v in groups.values()]
    return dict(sessions=len(values), incomplete=incomplete, invalid=invalid,
                interval_ms=None if invalid or incomplete else median_interval(values))


def compare(worker, settings, digest, hw, cancel, progress, report, *, task="chat",
            candidate="default", seed=None, preset=None, expected_runtime=None, native_threads=None, timed_prompt=None,
            batch_study=False, native_batch=None, execute_checks=False):
    from vulcaris.optimize import measure, PROMPTS
    from vulcaris.placement import batch_flags, load_results

    fixtures_by_pair = study_fixtures(task) if batch_study else scenarios(task)
    if execute_checks:
        from vulcaris import code_screen
        if task != "coding" or (native_threads and not batch_study):
            raise ValueError("Executable checks require paired coding screening.")
        if batch_study:
            code_screen.require_isolation()
            fixtures_by_pair = code_screen.study_checks(fixtures_by_pair)
        else:
            fixtures_by_pair = code_screen.fixtures(fixtures_by_pair)
    seed = random.SystemRandom().getrandbits(32) if seed is None else seed
    runtime = runtime_digest(hw.llama_server_path)
    if expected_runtime is not None and runtime != expected_runtime:
        raise ValueError("Runtime SHA-256 mismatch. Check the installed llama.cpp build.")
    protocol = dict(candidate=candidate, runtime_sha256=runtime,
                    fixtures_sha256=fixture_digest(fixtures_by_pair, timed_prompt or PROMPTS[task]))
    if execute_checks:
        protocol.update(execution="windows-appcontainer-job", code_limit=code_screen.LIMIT)
    if batch_study:
        protocol.update(study=code_screen.STUDY if execute_checks else "native-batch-v2", native_batch=native_batch)
    if native_threads:
        protocol["native_threads"] = native_threads
    if preset:
        protocol["tuning"] = preset.measurement.copy()
    worker.screen_placements = load_results()
    pairs = []
    report.update(schema=1, recorded=int(time.time()), run_id=uuid.uuid4().hex, workload=CODING if task == "coding" else WORKLOAD,
                  sha256=digest, protocol=protocol, order_seed=seed, order=run_order(seed),
                  requested=settings.copy(), build=engine_build(hw.llama_server_path), backend=hw.gpu_backend,
                  sampling=dict(temperature=0, seed=7, enable_thinking=False, cache_prompt=False),
                  pairs=pairs, outcome="failed")
    if execute_checks:
        report["workload"] = code_screen.STUDY if batch_study else "coding-executable-v1"
    try:
        for i, fixtures in enumerate(fixtures_by_pair):
            pair = {}
            pairs.append(pair)
            for arm in report["order"][i]:
                if cancel.is_set():
                    raise InterruptedError()
                mode = "stock" if arm == "stock" else (worker.placement_mode() if candidate == "default" else "plan")
                progress(f"Pair {i+1} of 5 · {arm} ({mode})")
                start = time.monotonic()
                try:
                    options = dict(settings, placement=mode)
                    if native_threads and arm == "stock":
                        options["_threads"] = native_threads
                        if native_batch:
                            options["_native_batch"] = native_batch
                    extra = dict(timed_prompt=timed_prompt) if timed_prompt else {}
                    if execute_checks:
                        extra["execute_checks"] = True
                    if (batch_study or execute_checks) and task == "coding":
                        extra["strict_output"] = True
                    row = measure(worker, options, task, cancel, repeats=1, fixtures=fixtures, **extra)
                except Exception:
                    pair[arm] = dict(elapsed_s=round(time.monotonic() - start, 3), failed=True)
                    raise
                pair[arm] = {k: row[k] for k in ("events", "launch", "load_s", "checks", "ram", "vram", "outcomes")}
                pair[arm]["mode"] = mode
                pair[arm]["min_available_gib"] = row["min_available_gib"]
                launch = row["launch"] or {}
                expected = dict(context=str(settings["context_length"]), threads=str(options["_threads"]),
                                cache_k=settings["kv_quant"], cache_v=settings["kv_quant"])
                if batch_study:
                    expected.update(batch_flags(preset.plan["llama_server_args"], options.get("_native_batch")))
                if preset and arm == "candidate":
                    args = preset.plan["llama_server_args"]
                    expected.update(layers=str(args[args.index("-ngl") + 1]),
                                    experts=args[args.index("-ot") + 1] if "-ot" in args else None)
                if any(launch.get(k) != v for k, v in expected.items()) or (
                        arm == "stock" and launch.get("fit") != "on"):
                    raise ValueError("Launch changed during screening. Check memory and retry.")
        if cancel.is_set():
            raise InterruptedError()
        rules = dict(tuned=bool(native_threads), batch=batch_study, count=len(fixtures_by_pair[0]))
        report["verdict"] = decision(pairs, **rules)
        deltas = _paired_deltas(pairs, **rules)
        if isinstance(deltas, list):
            center = median(deltas)
            report["stock_minus_candidate_ms"] = dict(values=deltas, median=center,
                                                       mad=median(abs(d - center) for d in deltas))
        for arm in ("stock", "candidate"):
            rows = [p[arm] for p in pairs]
            times = [r["events"][-1]["total_ms"] for r in rows]
            replies = [r["events"][-1] for r in rows]
            visible = [r["visible_ms"] for r in replies]
            checks = [event for row in rows for event in row["events"][:-1]]
            correct = [e["total_ms"] for e in checks if e["passed"]]
            available = [r["min_available_gib"] for r in rows]
            report[arm] = dict(missed=[e["check"] for e in checks if not e["passed"]],
                               correct_ms=median(correct) if correct else None,
                               failed_ms=round(sum(e["total_ms"] for e in checks if not e["passed"]), 1),
                               min_available_gib=min(available) if None not in available else None,
                               visible_ms=median(visible) if all(visible) else None,
                               decode=median(r["decode"] for r in replies),
                               mad_ms=round(median(abs(t - median(times)) for t in times), 3),
                               median_ms=median(times), low_ms=min(times), high_ms=max(times),
                               passed=sum(r["checks"] for r in rows),
                               ram=max((r["ram"] for r in rows if r["ram"]), default=None),
                               vram=max((r["vram"] for r in rows if r["vram"]), default=None))
        report["outcome"] = "complete"
        return report
    except InterruptedError:
        report["outcome"] = "cancelled"
        raise
