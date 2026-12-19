"""Built-in task cases and the personal report card for one scored run.

A report card states what a completed case shows and nothing more: which named checks
passed or failed under the recorded settings on this PC. It never turns a field match
into a general rating, and it keeps an unfinished run apart from a wrong answer.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from vulcaris.cases import digest

PRINT_SHOP = "print-shop-v1/release"
_FILES = ("01-Orders-SOP.txt", "02-Deposits-SOP.txt", "03-Press-MOP.txt", "04-Handover-SOP.txt",
          "05-Private-ledger.csv")
_PRINT_SHOP_PROMPT = (
    "You are checking a print shop's production board for today. The owner has settled a conflict "
    "between the procedures: Finance controls and there is no rush exception, so the press instruction "
    "that lets rush jobs start without a cleared deposit is superseded. A job may be released for setup "
    "only when the latest proof has written approval AND the cleared deposit is at least the deposit due. "
    "If either check fails or is unknown, the job is on HOLD. For each job ID give RELEASE or HOLD. "
    "Also give the role the press lead must notify when a test sheet does not match the approved proof."
)
_PRINT_SHOP_CHECKS = {"P-101": "RELEASE", "P-102": "HOLD", "P-103": "HOLD", "notify_on_mismatch": "coordinator"}

BUILTIN = {
    PRINT_SHOP: {"name": "Print shop / Release decisions", "kind": "qa", "vision": False,
                 "category": "Document extraction"},
    "night-signals-v1/saturday": {"name": "Festival / Saturday", "kind": "qa", "vision": True,
                                  "category": "Document extraction"},
    "night-signals-v1/matinee": {"name": "Festival / Matinee", "kind": "qa", "vision": True,
                                 "category": "Document extraction"},
}


def print_shop_case() -> dict[str, Any]:
    folder = Path(__file__).with_name("fixtures") / "print-shop-v1"
    sources = [{"name": name, "kind": "document",
                "pages": [(folder / name).read_text(encoding="utf-8").replace("\r\n", "\n").strip()]}
               for name in _FILES]
    return {"name": BUILTIN[PRINT_SHOP]["name"], "prompt": _PRINT_SHOP_PROMPT,
            "checks": dict(_PRINT_SHOP_CHECKS), "sources": sources}


def revision(case: dict[str, Any]) -> str:
    """Short identity of a case's prompt, sources and expected values. Edits change it."""
    return digest({k: case.get(k) for k in ("prompt", "checks", "sources", "assertions", "files")})[:12]


def expected_for(case_id: str, case: dict[str, Any] | None) -> dict[str, Any]:
    if case_id.startswith("night-signals-v1/"):
        from vulcaris.eval_vision import festival_expected

        return festival_expected(case_id.split("/")[-1])
    if case_id == PRINT_SHOP:
        return dict(_PRINT_SHOP_CHECKS)
    return dict((case or {}).get("checks") or {})


def _seconds(ms) -> float | None:
    return round(ms / 1000, 1) if isinstance(ms, (int, float)) else None


def build(report: dict[str, Any], *, case: dict[str, Any] | None = None, case_name: str = "",
          current_revision: str | None = None) -> dict[str, Any]:
    """Turn a saved case report into a report card. Works from the saved file alone."""
    from vulcaris.eval_vision import parse_answer

    checks = report.get("checks") if isinstance(report.get("checks"), dict) else {}
    coding = report.get("case_kind") == "coding" or report.get("task") == "personal-coding-case"
    expected = {} if coding else expected_for(str(report.get("case_id") or ""), case)
    parsed = None if coding else parse_answer(report.get("answer"))
    rows = []
    for field, ok in checks.items():
        if coding:
            want, got = "Test passes", "Passed" if ok else "Failed"
        else:
            want = expected.get(field, "Unavailable")
            got = parsed.get(field, "Not in the answer") if parsed is not None else "Not in the answer"
        rows.append({"field": field, "expected": want, "received": got, "passed": bool(ok)})
    attempted = len(rows)
    passed = sum(r["passed"] for r in rows)
    missed = [r["field"] for r in rows if not r["passed"]]
    error = str(report.get("error") or "")
    answered = coding or bool(str(report.get("answer") or "").strip())
    complete = attempted > 0 and answered and not report.get("truncated")
    if not complete:
        outcome = "incomplete"
    elif passed == attempted:
        outcome = "passed"
    elif passed:
        outcome = "partial"
    else:
        outcome = "failed"

    peak = report.get("peak_vram_gb")
    memory = {"peak_gpu_gb": peak if isinstance(peak, (int, float)) else None,
              "label": f"{peak:.2f} GiB peak GPU memory" if isinstance(peak, (int, float))
              else "GPU memory not measured on this PC",
              "reserve_met": report.get("reserve_met")}
    total, load = report.get("total_elapsed_ms"), report.get("setup_ms")
    answer_ms = total - load if isinstance(total, (int, float)) and isinstance(load, (int, float)) else None
    timing = {"load_s": _seconds(load), "first_token_s": _seconds(report.get("ttft_ms")),
              "answer_s": _seconds(answer_ms), "total_s": _seconds(total),
              "warm": False, "note": "Load is timed separately. Answer time starts once the model is ready"
              + (" and includes the model's reasoning." if report.get("reasoning_chars") else ".")}

    name = report.get("model_name") or report.get("model_id") or "This model"
    reason = ""
    if outcome == "incomplete":
        evidence = "The run stopped before its checks were scored. This is not a wrong answer."
        problem = error if error and not attempted else "no answer text was recorded."
        action = f"Fix the problem and run again: {problem}"
    else:
        evidence = (f"Completed, scored case: {passed} of {attempted} named checks passed under the recorded "
                    "settings on this PC. It does not rate the model in general.")
        if not coding and parsed is None:
            reason = "The answer was not a JSON object, so every field counted as missing."
        if outcome == "passed":
            action = (f"{name} passed every check on this task. Keep it for similar work, or compare a second "
                      "installed model to see whether a lighter one also passes.")
        else:
            action = (f"Inspect what {name} returned for {', '.join(missed[:3])}"
                      f"{' and more' if len(missed) > 3 else ''}, then compare another installed model on "
                      "the same case before relying on it for this task.")
            if reason:
                action = reason + " " + action
    if memory["reserve_met"] is False:
        action += " Peak GPU memory also exceeded your reserve, so other apps may be squeezed."

    rev = report.get("case_revision")
    stale = bool(current_revision and rev and rev != current_revision)
    if stale:
        evidence += " The case has changed since this run, so the result does not apply to the current checks."
    settings = report.get("settings") if isinstance(report.get("settings"), dict) else {}
    from vulcaris.cases import installation_id

    local = report.get("installation") in (None, installation_id())
    if not local:
        evidence += " Recorded on another installation, so it cannot inform recommendations on this PC."
    return {
        "local": local,
        "task": case_name or (case or {}).get("name") or str(report.get("case_id") or "Case"),
        "case_id": report.get("case_id"), "revision": rev, "stale": stale,
        "model_id": report.get("model_id"), "model_name": name, "settings": settings,
        "engine": report.get("backend_mode"), "recorded_at_utc": report.get("recorded_at_utc"),
        "outcome": outcome, "attempted": attempted, "passed": passed, "missed": missed,
        "checks": rows, "timing": timing, "memory": memory, "error": error if outcome == "incomplete" else "",
        "evidence": evidence, "next_action": action, "answer": report.get("answer"),
        "test_output": report.get("test_output") if coding else None,
    }


def _label(card, other):
    name = card["model_name"]
    if name == other["model_name"]:
        settings = card.get("settings") or {}
        name += f" ({settings.get('context_length', '?')} context, {str(settings.get('kv_quant', '?')).upper()} cache)"
    return name


def _changes(a, b) -> list[str]:
    out = []
    if a["model_id"] != b["model_id"]:
        out.append(f"Model: {a['model_name']} → {b['model_name']}")
    sa, sb = a.get("settings") or {}, b.get("settings") or {}
    for key, title in (("context_length", "Context"), ("kv_quant", "Cache precision"), ("reserve_gb", "Memory reserve")):
        if sa.get(key) != sb.get(key):
            out.append(f"{title}: {sa.get(key, 'not recorded')} → {sb.get(key, 'not recorded')}")
    if a.get("engine") != b.get("engine"):
        out.append(f"Engine: {a.get('engine')} → {b.get('engine')}")
    return out


def _all(total: int) -> str:
    return "the check" if total == 1 else f"all {total} checks"


def _close(x, y, *, rel, abs_):
    return abs(x - y) <= max(abs_, rel * max(x, y))


def compare(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """Compare two report cards for the same case. Correctness decides first; a faster miss never wins."""
    base = {"a": a, "b": b, "changes": _changes(a, b), "preferred": None, "notes": []}
    na, nb = _label(a, b), _label(b, a)
    if a["case_id"] != b["case_id"]:
        return {**base, "verdict": "not_comparable", "headline": "These runs used different cases, so they cannot be compared."}
    if not (a.get("local", True) and b.get("local", True)):
        return {**base, "verdict": "not_comparable",
                "headline": "One run was recorded on another installation. Compare runs from this PC only."}
    if a.get("stale") or b.get("stale") or (a.get("revision") and b.get("revision") and a["revision"] != b["revision"]):
        return {**base, "verdict": "not_comparable",
                "headline": "The case changed between these runs. Run both again on the current version."}
    unfinished = [n for n, c in ((na, a), (nb, b)) if c["outcome"] == "incomplete"]
    if unfinished:
        return {**base, "verdict": "inconclusive",
                "headline": f"{' and '.join(unfinished)} did not finish, so there is nothing to compare yet. "
                            "An unfinished run is not a wrong answer. Run it again."}
    total = a["attempted"]
    pa, pb = a["outcome"] == "passed", b["outcome"] == "passed"

    def misses(card, name):
        return f"{name} missed {', '.join(card['missed'])} ({card['passed']} of {card['attempted']})."

    if pa != pb:
        win, lose, wn, ln = (a, b, na, nb) if pa else (b, a, nb, na)
        headline = (f"Keep {wn}. It passed {_all(total)}. {misses(lose, ln)} "
                    "A missed check outweighs any speed or memory advantage.")
        if win.get("memory", {}).get("reserve_met") is False:
            headline += f" {wn} did exceed your memory reserve, so other apps may be squeezed."
        return {**base, "verdict": "one_passes", "preferred": win["model_id"], "preferred_name": wn, "headline": headline}
    if not pa:
        headline = f"Neither passed every check. {misses(a, na)} {misses(b, nb)}"
        both = [f for f in a["missed"] if f in b["missed"]]
        if both:
            headline += f" Both missed {', '.join(both)}."
        headline += " Neither is recommended for this task yet. Try a larger model or check the case."
        return {**base, "verdict": "neither_passes", "headline": headline}

    # Both passed every check: compare cost, keeping ties and unknowns visible.
    notes = ["One run each. Repeat both before relying on a small difference."]
    over = [n for n, c in ((na, a), (nb, b)) if c.get("memory", {}).get("reserve_met") is False]
    ma, mb = a["memory"].get("peak_gpu_gb"), b["memory"].get("peak_gpu_gb")
    ta, tb = a["timing"].get("answer_s"), b["timing"].get("answer_s")
    parts, lighter, faster = [], None, None
    if ma is None or mb is None:
        parts.append("GPU memory was not measured for both runs, so memory is not compared.")
    elif _close(ma, mb, rel=0.05, abs_=0.25):
        parts.append(f"Peak GPU memory was about the same ({ma:.2f} and {mb:.2f} GiB).")
    else:
        lighter = (na, a) if ma < mb else (nb, b)
        parts.append(f"{lighter[0]} used less GPU memory ({min(ma, mb):.2f} vs {max(ma, mb):.2f} GiB).")
    if ta is None or tb is None:
        parts.append("Answer time was not recorded for both runs.")
    elif _close(ta, tb, rel=0.10, abs_=0.3):
        parts.append(f"Answer time was about the same ({ta:.1f} and {tb:.1f} s).")
    else:
        faster = (na, a) if ta < tb else (nb, b)
        parts.append(f"{faster[0]} answered faster in this run ({min(ta, tb):.1f} vs {max(ta, tb):.1f} s).")
    preferred = None
    candidates = [c for c in (lighter, faster) if c and (c[0] not in over)]
    if over and len(over) == 1:
        keep = (nb, b) if over[0] == na else (na, a)
        preferred = keep
        parts.append(f"{over[0]} exceeded your memory reserve, so {keep[0]} is the safer choice.")
    elif candidates and (not lighter or not faster or lighter[0] == faster[0]):
        preferred = candidates[0]
        parts.append(f"Both are correct here. {preferred[0]} costs less on this PC.")
    else:
        parts.append("Both are correct here and neither is clearly cheaper. Keep the one you prefer.")
    return {**base, "verdict": "both_pass", "preferred": preferred[1]["model_id"] if preferred else None,
            "preferred_name": preferred[0] if preferred else None,
            "headline": f"Both passed {_all(total)}. " + " ".join(parts), "notes": notes}
