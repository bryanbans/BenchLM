"""Check a performance-profile change before applying it, and keep the setup it replaces.

A check runs the same tasks on the current and the proposed cache precision, one after the other, on
the same model and context. It never changes the saved settings. Applying is a separate step that
first saves the current setup, so it can be restored and checked again later.

Reverting restores a setting. It does not roll back the engine or the app: engine updates and
earlier app versions have their own protections.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from vulcaris.runtime_profiles import RUNTIME_PROFILES
from vulcaris.storage import vulcaris_home
from vulcaris.update_check import (FASTER_DECODE, MIN_FIRST_TOKEN_MS, MIN_LOAD_S, SLOWER_DECODE,
                                   SLOWER_FIRST_TOKEN, SLOWER_LOAD)

NAMES = {"quality": "Quality", "balanced": "Balanced", "max_speed": "Max Speed"}
CACHE = {"f16": "FP16", "q8_0": "8-bit", "q4_0": "4-bit"}
MAX_USER_CHECKS = 4
MIN_FREE_BYTES = 64 * 1024 * 1024
SAMPLE = "sample"


def _root() -> Path:
    return vulcaris_home() / "setup-checks"


def _previous_path() -> Path:
    return vulcaris_home() / "previous-setup.json"


def _write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=".setup-",
                                         suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def enough_disk(path: Path | None = None) -> bool:
    target = path or vulcaris_home()
    try:
        return shutil.disk_usage(target).free >= MIN_FREE_BYTES
    except OSError:
        return False


def _median(values: list[float]) -> float | None:
    values = sorted(v for v in values if isinstance(v, (int, float)))
    if not values:
        return None
    mid = len(values) // 2
    return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2


def scored(report: dict[str, Any]) -> bool:
    """A run decides pass or fail when the model answered on the requested setup. A reply that ran to
    the token limit is the model's answer on that setup, so it counts as a failure."""
    if report.get("backend_mode") != "llama-server":
        return False
    return bool(report.get("truncated")) or (bool(report.get("checks")) and "answer" in report)


def _passed(report: dict[str, Any]) -> bool:
    return bool(report.get("passed")) and not report.get("truncated")


def summary(reports: list[dict[str, Any]]) -> dict[str, Any]:
    plans = [r.get("plan") or {} for r in reports]
    peaks = [r["peak_vram_gb"] for r in reports if isinstance(r.get("peak_vram_gb"), (int, float))]
    load = _median([r["setup_ms"] / 1000 for r in reports if isinstance(r.get("setup_ms"), (int, float))])
    return {
        "load_s": None if load is None else round(load, 1),
        "first_token_ms": _median([r.get("ttft_ms") for r in reports]),
        "decode_tok_s": _median([r.get("decode_tok_s") for r in reports]),
        "peak_vram_gb": round(max(peaks), 1) if peaks else None,
        "kv_quant": sorted({p.get("kv_quant") for p in plans if p.get("kv_quant")}),
        "context": sorted({p.get("recommended_context") for p in plans if p.get("recommended_context")}),
        "gpu_layers": sorted({p.get("gpu_layers") for p in plans if p.get("gpu_layers") is not None}),
    }


def _seconds(ms: float) -> str:
    return f"{ms / 1000:.1f} s" if ms >= 1000 else f"{ms:.0f} ms"


def decide(trial: dict[str, Any]) -> dict[str, Any]:
    """Keep, apply or inconclusive, with the reasons. Required checks decide first, then speed."""
    cur_name, new_name = NAMES[trial["current"]], NAMES[trial["proposed"]]
    keep: list[str] = []
    unknown: list[str] = []
    notes: list[str] = []
    sides = {side: summary([c[side] for c in trial["checks"] if c.get(side)]) for side in ("before", "after")}
    wanted = RUNTIME_PROFILES[trial["proposed"]]
    if sides["after"]["kv_quant"] and sides["after"]["kv_quant"] != [wanted]:
        unknown.append(f"{new_name} could not use its {CACHE[wanted]} cache on this model, so it was not measured.")
    if sides["before"]["context"] != sides["after"]["context"]:
        unknown.append("The two setups ran with different context windows, so they cannot be compared.")
    for check in trial["checks"]:
        before, after = check.get("before"), check.get("after")
        if not before or not after or not scored(before) or not scored(after):
            unknown.append(f"{check['name']} could not be scored on both setups.")
        elif _passed(before) and not _passed(after):
            cut = " The reply ran to the token limit without finishing." if after.get("truncated") else ""
            keep.append(f"{check['name']} passed on {cur_name} and failed on {new_name}.{cut}")
        elif not _passed(before) and _passed(after):
            notes.append(f"{check['name']} failed on {cur_name} and passed on {new_name}.")
        elif not _passed(before):
            notes.append(f"{check['name']} fails on both setups, so it does not decide this change.")
    if not trial["checks"]:
        unknown.append("No check ran.")
    if not any(c["kind"] == "correction" for c in trial["checks"]):
        notes.append("None of your own saved checks ran. Save one with Correct this answer to protect your work.")
    b, a = sides["before"], sides["after"]
    if b["decode_tok_s"] and a["decode_tok_s"]:
        change = a["decode_tok_s"] / b["decode_tok_s"] - 1
        if change <= SLOWER_DECODE:
            keep.append(f"Generation fell from {b['decode_tok_s']:g} to {a['decode_tok_s']:g} tokens a second.")
        elif change >= FASTER_DECODE:
            notes.append(f"Generation rose from {b['decode_tok_s']:g} to {a['decode_tok_s']:g} tokens a second.")
    else:
        unknown.append("The generation rate was not measured on both setups.")
    if b["first_token_ms"] and a["first_token_ms"]:
        if (a["first_token_ms"] - b["first_token_ms"] >= MIN_FIRST_TOKEN_MS
                and a["first_token_ms"] >= b["first_token_ms"] * (1 + SLOWER_FIRST_TOKEN)):
            keep.append(f"The first word took {_seconds(a['first_token_ms'])} instead of {_seconds(b['first_token_ms'])}.")
    if b["load_s"] and a["load_s"]:
        if a["load_s"] - b["load_s"] >= MIN_LOAD_S and a["load_s"] >= b["load_s"] * (1 + SLOWER_LOAD):
            keep.append(f"Loading took {a['load_s']:g} s instead of {b['load_s']:g} s.")
    if b["peak_vram_gb"] is not None and a["peak_vram_gb"] is not None and abs(a["peak_vram_gb"] - b["peak_vram_gb"]) >= 0.1:
        less = b["peak_vram_gb"] > a["peak_vram_gb"]
        notes.append(f"{new_name} used {abs(b['peak_vram_gb'] - a['peak_vram_gb']):.1f} GB "
                     f"{'less' if less else 'more'} GPU memory.")
    notes.append("Each setup ran each check once. Small speed differences can be noise.")
    if keep:
        verdict, headline = "keep", f"Keep {cur_name}."
    elif unknown:
        verdict, headline = "inconclusive", "Not enough evidence to recommend this change."
    else:
        verdict, headline = "apply", f"{new_name} passed every check {cur_name} passed, without slowing down."
    return {"verdict": verdict, "headline": headline, "reasons": keep + unknown, "notes": notes,
            "before": b, "after": a}


def _side(report: dict[str, Any] | None) -> dict[str, Any] | None:
    if report is None:
        return None
    keep = ("passed", "checks", "error", "setup_ms", "ttft_ms", "decode_tok_s", "peak_vram_gb",
            "backend_mode", "truncated", "plan", "answer", "explanation")
    side = {k: report[k] for k in keep if k in report}
    if isinstance(side.get("plan"), dict):
        side["plan"] = {k: side["plan"].get(k) for k in ("kv_quant", "recommended_context", "gpu_layers", "fit_label")}
    if isinstance(side.get("answer"), str):
        side["answer"] = side["answer"][:2000]
    return side


def run(*, model_id: str, model_name: str, context_length: int, reserve_gb: float, current: str, proposed: str,
        checks: list[dict[str, Any]], run_check: Callable[[dict[str, Any], str], dict[str, Any]],
        restore: Callable[[], Any], cancelled: Callable[[], bool] = lambda: False,
        progress: Callable[[dict[str, Any]], None] = lambda event: None) -> dict[str, Any]:
    """Run every check on the current then the proposed profile, then restore the current setup."""
    if current not in RUNTIME_PROFILES or proposed not in RUNTIME_PROFILES or current == proposed:
        raise ValueError("Choose a different performance profile to check.")
    trial = {"id": uuid.uuid4().hex, "started_at": time.time(), "model_id": model_id, "model_name": model_name,
             "context_length": context_length, "reserve_gb": reserve_gb, "current": current,
             "proposed": proposed, "checks": [], "status": "running"}
    total = len(checks) * 2
    done = 0
    try:
        for check in checks:
            entry = {k: check[k] for k in ("id", "kind", "name")}
            trial["checks"].append(entry)
            for side, profile in (("before", current), ("after", proposed)):
                if cancelled():
                    trial["status"] = "cancelled"
                    break
                progress({"done": done, "total": total, "check": check["name"], "profile": NAMES[profile]})
                try:
                    entry[side] = _side(run_check(check, RUNTIME_PROFILES[profile]))
                except (OSError, ValueError, KeyError, RuntimeError) as exc:
                    entry[side] = {"error": str(exc)}
                done += 1
            if trial["status"] == "cancelled":
                break
    finally:
        progress({"done": done, "total": total, "phase": "restoring", "profile": NAMES[current]})
        try:
            restore()
            trial["restored"] = True
        except (OSError, ValueError, RuntimeError) as exc:
            trial["restored"] = False
            trial["restore_error"] = str(exc)
    if trial["status"] != "cancelled":
        trial["status"] = "complete"
        trial["decision"] = decide(trial)
    trial["finished_at"] = time.time()
    _write(_root() / f"{trial['id']}.json", trial)
    return trial


def get(trial_id: str) -> dict[str, Any]:
    if not isinstance(trial_id, str) or len(trial_id) != 32 or any(c not in "0123456789abcdef" for c in trial_id):
        raise ValueError("This setup check is no longer on this PC.")
    path = _root() / f"{trial_id}.json"
    if not path.is_file():
        raise ValueError("This setup check is no longer on this PC.")
    return json.loads(path.read_text(encoding="utf-8"))


def latest() -> dict[str, Any] | None:
    root = _root()
    newest = None
    for path in root.glob("*.json") if root.exists() else []:
        try:
            trial = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if newest is None or trial.get("finished_at", 0) >= newest.get("finished_at", 0):
            newest = trial
    return newest


def previous() -> dict[str, Any] | None:
    try:
        return json.loads(_previous_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def inventory(chats_root: Path, spaces_root: Path) -> dict[str, int]:
    """Counts that a setting change must not touch: saved chats, Spaces and the files in them."""
    chats = sum(1 for _ in chats_root.glob("*.json")) if chats_root.exists() else 0
    spaces = files = 0
    for path in spaces_root.glob("*.json") if spaces_root.exists() else []:
        try:
            files += len(json.loads(path.read_text(encoding="utf-8")).get("sources") or [])
            spaces += 1
        except (OSError, ValueError, AttributeError):
            continue
    return {"chats": chats, "spaces": spaces, "files": files}


def apply(trial: dict[str, Any], config_profile: str, snapshot: dict[str, int], override: bool = False) -> dict[str, Any]:
    """Save the current setup to revert to. Returns the record; the caller then saves the new profile."""
    if trial.get("status") != "complete":
        raise ValueError("This setup check did not finish. Check again before applying.")
    if config_profile != trial["current"]:
        raise ValueError("Your performance profile changed after this check. Check again before applying.")
    if trial["decision"]["verdict"] != "apply" and not override:
        raise ValueError("This check did not recommend the change. Confirm to apply it anyway.")
    if not enough_disk():
        raise ValueError("Free some disk space first. Vulcaris could not keep a copy of your current setup, "
                         "so nothing changed.")
    record = {"version": 1, "runtime_profile": trial["current"], "applied": trial["proposed"],
              "model_id": trial["model_id"], "model_name": trial["model_name"],
              "context_length": trial["context_length"], "reserve_gb": trial["reserve_gb"],
              "trial_id": trial["id"], "saved_at": time.time(), "inventory": snapshot,
              "overridden": bool(override and trial["decision"]["verdict"] != "apply")}
    try:
        _write(_previous_path(), record)
    except OSError as exc:
        raise ValueError(f"Vulcaris could not keep a copy of your current setup, so nothing changed. {exc}") from exc
    return record


def finish_revert(record: dict[str, Any], results: list[dict[str, Any]], snapshot: dict[str, int],
                  model_missing: bool) -> dict[str, Any]:
    """Compare the restored setup with the check run before the change."""
    trial = None
    try:
        trial = get(record["trial_id"])
    except (ValueError, OSError, KeyError):
        pass
    expected = {c["id"]: (c.get("before") or {}).get("passed") for c in (trial or {}).get("checks", [])}
    lines = []
    same = True
    for result in results:
        before = expected.get(result["id"])
        now = _passed(result["report"]) if scored(result["report"]) else None
        if now is None:
            same = False
            lines.append(f"{result['name']} could not be scored after restoring.")
        elif before is not None and now != before:
            same = False
            lines.append(f"{result['name']} {'passed' if now else 'failed'} after restoring, and "
                         f"{'passed' if before else 'failed'} before the change.")
        else:
            lines.append(f"{result['name']} {'passed' if now else 'failed'}, as before the change.")
    if model_missing:
        same = False
        lines.append(f"{record['model_name']} is no longer installed, so the checks could not run again.")
    kept = snapshot == record.get("inventory")
    lines.append(f"{snapshot['chats']} saved chats, {snapshot['spaces']} Spaces and {snapshot['files']} Space files "
                 "are still here." if kept else
                 "The number of saved chats, Spaces or Space files changed after the profile was applied. "
                 "Check that this was you.")
    outcome = {"restored": record["runtime_profile"], "matches": same and bool(results), "lines": lines,
               "files_intact": kept, "checked_at": time.time()}
    done = dict(record, reverted=outcome)
    _write(_root() / "last-revert.json", done)
    _previous_path().unlink(missing_ok=True)
    return outcome


def last_revert() -> dict[str, Any] | None:
    try:
        return json.loads((_root() / "last-revert.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
