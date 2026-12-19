"""Compare a benchmark with the same setup measured on an earlier Vulcaris version or engine build.

Runs come from local benchmark history, newest first. Only the user's own choices must match: the
machine, model file, context, cache, preset, reserve and test length. Choices Vulcaris makes, such as
GPU layers, placement and threads, can change with an update, so they are shown, not required.
"""

from __future__ import annotations

from typing import Any

SAME_SETUP = ("machine", "model_id", "sha256", "context_length", "kv_quant", "preset", "reserve_gib",
              "tuning_task", "duration_s")
PLANNED = ("planned_backend", "gpu_layers", "placement", "threads")

SLOWER_DECODE = -0.10      # 10% fewer tokens per second
SLOWER_FIRST_TOKEN = 0.25  # 25% longer wait, and at least MIN_FIRST_TOKEN_MS
MIN_FIRST_TOKEN_MS = 100
SLOWER_LOAD = 0.50         # 50% longer load, and at least MIN_LOAD_S
MIN_LOAD_S = 2.0
FASTER_DECODE = 0.10


def _version(run: dict[str, Any]) -> tuple[Any, Any]:
    return run.get("app"), run.get("build")


def same_setup(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return all(a.get(k) == b.get(k) for k in SAME_SETUP)


def baseline_for(runs: list[dict[str, Any]], current: dict[str, Any]) -> dict[str, Any] | None:
    """The newest run of the same setup recorded on a different app version or engine build."""
    for run in runs:
        if run.get("id") is not None and run.get("id") == current.get("id"):
            continue
        if same_setup(run, current) and _version(run) != _version(current) and run.get("decode_tok_s"):
            return run
    return None


def _change(new: Any, old: Any) -> float | None:
    if not isinstance(new, (int, float)) or not isinstance(old, (int, float)) or old <= 0:
        return None
    return new / old - 1


def compare(current: dict[str, Any], previous: dict[str, Any]) -> dict[str, Any]:
    decode = _change(current.get("decode_tok_s"), previous.get("decode_tok_s"))
    first = _change(current.get("first_token_ms"), previous.get("first_token_ms"))
    load = _change(current.get("load_s"), previous.get("load_s"))
    reasons: list[str] = []
    if decode is not None and decode <= SLOWER_DECODE:
        reasons.append(f"Generation is {abs(decode) * 100:.0f}% slower")
    if (first is not None and first >= SLOWER_FIRST_TOKEN
            and current["first_token_ms"] - previous["first_token_ms"] >= MIN_FIRST_TOKEN_MS):
        reasons.append(f"The first token takes {first * 100:.0f}% longer")
    if load is not None and load >= SLOWER_LOAD and current["load_s"] - previous["load_s"] >= MIN_LOAD_S:
        reasons.append(f"Loading takes {load * 100:.0f}% longer")
    passed, before = current.get("chat_checks_passed"), previous.get("chat_checks_passed")
    if isinstance(passed, int) and isinstance(before, int) and passed < before:
        reasons.append(f"Fewer chat checks passed ({passed} vs {before})")
    if reasons:
        verdict = "slower"
    elif decode is not None and decode >= FASTER_DECODE:
        verdict = "faster"
    else:
        verdict = "same"
    planned = {k: {"before": previous.get(k), "now": current.get(k)} for k in PLANNED
               if previous.get(k) != current.get(k)}
    return {
        "verdict": verdict,
        "reasons": reasons,
        "before": {"app": previous.get("app"), "build": previous.get("build"), "recorded": previous.get("recorded"),
                   "decode_tok_s": previous.get("decode_tok_s"), "first_token_ms": previous.get("first_token_ms"),
                   "load_s": previous.get("load_s"), "chat_checks_passed": before},
        "now": {"app": current.get("app"), "build": current.get("build"), "recorded": current.get("recorded"),
                "decode_tok_s": current.get("decode_tok_s"), "first_token_ms": current.get("first_token_ms"),
                "load_s": current.get("load_s"), "chat_checks_passed": passed},
        "change": {"decode": decode, "first_token": first, "load": load},
        "planned_changes": planned,
        "summary": summary(verdict, reasons, previous, current, decode),
    }


def _label(run: dict[str, Any]) -> str:
    app, build = run.get("app") or "an earlier version", run.get("build")
    return f"Vulcaris {app}" + (f" with engine {build}" if build else "")


def summary(verdict: str, reasons: list[str], previous: dict[str, Any], current: dict[str, Any],
            decode: float | None) -> str:
    then = _label(previous)
    if verdict == "slower":
        return (f"Slower than on {then}. " + ". ".join(reasons) + ". Run the test again to confirm, since one run "
                "can vary. If it stays slower, open Vulcaris (previous version) from the Start menu.")
    if decode is None:
        speed = ""
    elif abs(decode) < 0.01:
        speed = " (generation speed within 1%)"
    else:
        speed = f" ({decode * 100:+.0f}% generation speed)"
    if verdict == "faster":
        return f"Faster than on {then}{speed}."
    return f"About the same as on {then}{speed}."


def pending(runs: list[dict[str, Any]], app: str, build: str | None,
            machine: str | None = None) -> list[dict[str, Any]]:
    """Setups last measured on another version or engine build, newest first, one per setup."""
    seen: list[dict[str, Any]] = []
    out: list[dict[str, Any]] = []
    for run in runs:
        if machine and run.get("machine") != machine:
            continue
        if any(same_setup(run, other) for other in seen):
            continue
        seen.append(run)
        if run.get("decode_tok_s") and (run.get("app"), run.get("build")) != (app, build):
            out.append({"model_id": run.get("model_id"), "app": run.get("app"), "build": run.get("build"),
                        "recorded": run.get("recorded"), "duration_s": run.get("duration_s"),
                        "preset": run.get("preset"), "decode_tok_s": run.get("decode_tok_s")})
    return out
