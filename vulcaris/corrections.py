"""Corrections saved as local checks.

When an answer gets one fact wrong, the owner writes down the question, the field, the
correct value, how to compare it and the passage that proves it. After the owner approves
it, the correction becomes a check any installed model can run. The correct value is never
sent to the model. Saving a correction does not retrain or change any model.

Each edit adds a version. A run records the version it was scored against, so a result
from an earlier version is shown as outdated rather than applied to new expectations.
Corrections made in a Space belong to that Space and are deleted with it. Runs are kept
with their correction, apart from ordinary benchmark history and result sharing.
"""

from __future__ import annotations

import json
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from vulcaris.cases import digest, validate_case
from vulcaris.storage import vulcaris_home

RULES = {
    "same_text": "Same words (ignores capitals, spacing and end punctuation)",
    "exact": "Exact text",
    "number": "Same number (ignores currency signs and thousands separators)",
    "includes": "Includes these words",
}
MAX_CORRECTIONS = 500
MAX_VERSIONS = 50
PREFIX = "correction/"
_lock = threading.Lock()
_EDGE = " \t\r\n.,;:!?\"'`*()[]“”‘’"


def _root(base_dir: Path | None = None) -> Path:
    return Path(base_dir) if base_dir else vulcaris_home() / "corrections"


def _safe_id(cid: Any) -> str:
    if not isinstance(cid, str) or not re.fullmatch(r"[a-f0-9]{32}", cid):
        raise ValueError("Unknown correction.")
    return cid


def _path(cid: str, base_dir: Path | None = None) -> Path:
    return _root(base_dir) / _safe_id(cid) / "correction.json"


def runs_dir(cid: str, base_dir: Path | None = None) -> Path:
    return _root(base_dir) / _safe_id(cid) / "runs"


def _write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(uuid4().hex + ".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _norm(text: Any) -> str:
    return " ".join(str(text or "").split()).casefold()


def _fingerprint(text: str) -> str:
    import hashlib

    return hashlib.sha256(" ".join(str(text or "").split()).encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- comparison

def _as_text(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return json.dumps(value)
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _words(text: str) -> str:
    return " ".join(str(text).split()).strip(_EDGE).casefold()


def _number(text: str) -> float | None:
    s = str(text).strip().strip(" \t\r\n,;:!?\"'`*“”‘’")
    s = re.sub(r"(?<=\d)\.$", "", s)
    s = re.sub(r"(?i)\b(usd|eur|gbp|dollars?|euros?|pounds?)\b", "", s)
    s = re.sub(r"[$€£\s]", "", s)
    if re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+(\.\d+)?", s):
        s = s.replace(",", "")
    s = s.rstrip("%")
    if not re.fullmatch(r"[-+]?(\d+(\.\d*)?|\.\d+)", s):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _quote(text: str, limit: int = 120) -> str:
    text = " ".join(str(text).split())
    return "“" + (text if len(text) <= limit else text[:limit - 1] + "…") + "”"


def compare(received: Any, expected: str, rule: str, field: str = "the field") -> tuple[bool, str]:
    """Compare one value. Returns whether it passed and a plain explanation."""
    if received is None:
        return False, f"The answer had no value for “{field}”."
    got = _as_text(received)
    if rule == "number":
        want, have = _number(expected), _number(got)
        if have is None:
            return False, f"Expected the number {expected}. The answer gave {_quote(got)}, which is not a single number."
        if want is not None and abs(want - have) <= 1e-9 * max(1.0, abs(want)):
            same = got.strip() == expected.strip()
            return True, "Same number." if same else f"Same number, written as {_quote(got)}."
        return False, f"Expected {expected}. The answer said {_quote(got)}."
    if rule == "exact":
        if got.strip() == expected.strip():
            return True, "Exact match."
        if _words(got) == _words(expected):
            return False, (f"The answer said {_quote(got)}. It matches except for capitals, spacing or punctuation, "
                           "and this check requires exact text.")
        return False, f"Expected {_quote(expected)}. The answer said {_quote(got)}."
    if rule == "includes":
        want, have = _words(expected), _words(got)
        if want and re.search(r"(?<!\w)" + re.escape(want) + r"(?!\w)", have):
            return True, "The expected words are in the answer." if have != want else "Same words."
        return False, f"The answer {_quote(got)} does not include {_quote(expected)}."
    if _words(got) == _words(expected):
        return True, "Same words." if got.strip() == expected.strip() else f"Same words, written as {_quote(got)}."
    return False, f"Expected {_quote(expected)}. The answer said {_quote(got)}."


def extract(answer: Any) -> dict[str, Any] | None:
    """The JSON object in an answer: the whole reply, a fenced block or the first object in the text."""
    from vulcaris.eval_vision import parse_answer

    parsed = parse_answer(answer)
    if parsed is not None:
        return parsed
    text = str(answer or "")
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            value, _ = decoder.raw_decode(text, match.start())
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


def field_value(parsed: dict[str, Any] | None, field: str) -> Any:
    if not parsed:
        return None
    if field in parsed:
        return parsed[field]
    want = _norm(field)
    return next((v for k, v in parsed.items() if _norm(k) == want), None)


def explain(answer: Any, version: dict[str, Any]) -> dict[str, Any]:
    field = version["field"]
    parsed = extract(answer)
    if parsed is None:
        return {"field": field, "expected": version["expected"], "received": None, "passed": False,
                "reason": "The answer was not a JSON object, so Vulcaris could not read a value for "
                          f"“{field}”. Open the full answer below."}
    value = field_value(parsed, field)
    ok, reason = compare(value, version["expected"], version["rule"], field)
    return {"field": field, "expected": version["expected"], "received": None if value is None else _as_text(value),
            "passed": ok, "reason": reason}


def checker(version: dict[str, Any]):
    return lambda answer: {version["field"]: explain(answer, version)["passed"]}


# ---------------------------------------------------------------- validation

def _clean(value: Any, limit: int, label: str, required: bool = True) -> str:
    text = str(value or "").strip() if isinstance(value, (str, int, float)) else ""
    if required and not text:
        raise ValueError(f"Enter {label}.")
    if len(text) > limit:
        raise ValueError(f"Keep {label} under {limit} characters.")
    return text


def _sources(payload: dict[str, Any], space: dict[str, Any] | None) -> list[dict[str, Any]]:
    if space is not None:
        names = payload.get("files")
        if not isinstance(names, list):
            raise ValueError("Choose the files to send with this check.")
        by_name = {s.get("name"): s for s in space.get("sources", []) if s.get("kind") == "document"}
        out = []
        for name in dict.fromkeys(str(n) for n in names):
            if name not in by_name:
                raise ValueError(f"{name} is not a text file in this Space.")
            out.append({"name": name, "kind": "document", "pages": list(by_name[name].get("pages") or [])})
        return out
    raw = payload.get("sources") or []
    if not isinstance(raw, list):
        raise ValueError("Invalid files.")
    out = []
    for item in raw:
        if isinstance(item, dict) and isinstance(item.get("pages"), list) and item.get("kind", "document") == "document":
            out.append({"name": str(item.get("name") or ""), "kind": "document",
                        "pages": [str(p) for p in item["pages"]]})
    return out


def _excerpt(raw: Any, sources: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not sources:
        return None
    if not isinstance(raw, dict):
        raise ValueError("Select the passage that shows the correct answer.")
    name = str(raw.get("source") or "")
    source = next((s for s in sources if s["name"] == name), None)
    if source is None:
        raise ValueError("The passage must come from one of the files sent with this check.")
    try:
        page = int(raw.get("page") or 1)
    except (TypeError, ValueError):
        raise ValueError("Choose a page number.") from None
    if not 1 <= page <= len(source["pages"]):
        raise ValueError(f"{name} has no page {page}.")
    text = " ".join(str(raw.get("text") or "").split())[:1200]
    if len(text) < 4 or _norm(text) not in _norm(source["pages"][page - 1]):
        raise ValueError(f"Copy the passage exactly from {name} page {page}. Vulcaris could not find it there.")
    return {"source": name, "page": page, "text": text, "fingerprint": _fingerprint(source["pages"][page - 1])}


def _version(payload: dict[str, Any], space: dict[str, Any] | None) -> dict[str, Any]:
    if payload.get("approved") is not True:
        raise ValueError("Confirm that you checked the correct answer and the passage before saving.")
    question = _clean(payload.get("question"), 4000, "the question")
    field = " ".join(_clean(payload.get("field"), 100, "what to check").split())
    if field.lower() in {"__proto__", "constructor", "prototype"}:
        raise ValueError("Use a descriptive name for what to check.")
    expected = _clean(payload.get("expected"), 500, "the correct answer")
    wrong = _clean(payload.get("wrong"), 500, "the wrong answer", required=False)
    rule = payload.get("rule") if payload.get("rule") in RULES else None
    if rule is None:
        raise ValueError("Choose how to compare the answer.")
    if rule == "number" and _number(expected) is None:
        raise ValueError("The correct answer must be a single number for this comparison.")
    if not compare(expected, expected, rule, field)[0]:
        raise ValueError("The correct answer does not pass its own comparison. Choose another comparison.")
    if wrong and compare(wrong, expected, rule, field)[0]:
        raise ValueError(f"This comparison would accept the wrong answer {_quote(wrong)}. "
                         "Choose a stricter comparison or check the correct answer.")
    sources = _sources(payload, space)
    excerpt = _excerpt(payload.get("excerpt"), sources)
    version = {"question": question, "field": field, "expected": expected, "wrong": wrong, "rule": rule,
               "excerpt": excerpt, "sources": sources}
    validate_case(case_for_version(version))
    return version


def _revision(version: dict[str, Any]) -> str:
    return digest({k: version.get(k) for k in ("question", "field", "expected", "rule", "sources")})[:12]


def case_for_version(version: dict[str, Any]) -> dict[str, Any]:
    """The case a model runs: the question and files only. The correct value stays with the scorer."""
    return {"name": "Correction: " + version["field"], "prompt": version["question"],
            "checks": {version["field"]: version["expected"]}, "sources": version["sources"]}


# ---------------------------------------------------------------- records

def get(cid: str, base_dir: Path | None = None) -> dict[str, Any]:
    path = _path(cid, base_dir)
    if not path.is_file():
        raise ValueError("This correction is no longer on this PC.")
    return json.loads(path.read_text(encoding="utf-8"))


def current(record: dict[str, Any]) -> dict[str, Any]:
    return record["versions"][-1]


def records(base_dir: Path | None = None) -> list[dict[str, Any]]:
    root = _root(base_dir)
    out = []
    for path in root.glob("*/correction.json") if root.exists() else []:
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda r: r.get("updated_at", 0), reverse=True)


def save(payload: dict[str, Any], space: dict[str, Any] | None = None, base_dir: Path | None = None) -> dict[str, Any]:
    version = _version(payload, space)
    with _lock:
        if len(records(base_dir)) >= MAX_CORRECTIONS:
            raise ValueError(f"Delete an older correction first. Vulcaris keeps up to {MAX_CORRECTIONS}.")
        now = time.time()
        record = {"id": uuid4().hex, "space_id": space["id"] if space else None, "created_at": now,
                  "updated_at": now,
                  "versions": [{**version, "version": 1, "approved_at": now, "revision": _revision(version)}]}
        _write(_path(record["id"], base_dir), record)
    return record


def revise(cid: str, payload: dict[str, Any], space: dict[str, Any] | None = None,
           base_dir: Path | None = None) -> dict[str, Any]:
    with _lock:
        record = get(cid, base_dir)
        if record.get("space_id") != (space["id"] if space else None):
            raise ValueError("This correction belongs to another Space.")
        version = _version(payload, space)
        last = current(record)
        if _revision(version) == last["revision"] and version["excerpt"] == last.get("excerpt") \
                and version["wrong"] == last.get("wrong"):
            raise ValueError("Nothing changed.")
        if len(record["versions"]) >= MAX_VERSIONS:
            raise ValueError("This correction has too many versions. Save a new correction instead.")
        now = time.time()
        record["versions"].append({**version, "version": last["version"] + 1, "approved_at": now,
                                   "revision": _revision(version)})
        record["updated_at"] = now
        _write(_path(cid, base_dir), record)
    return record


def delete(cid: str, base_dir: Path | None = None) -> bool:
    folder = _root(base_dir) / _safe_id(cid)
    if not folder.is_dir():
        return False
    shutil.rmtree(folder)
    return True


def delete_for_space(space_id: str, base_dir: Path | None = None) -> int:
    gone = 0
    for record in records(base_dir):
        if record.get("space_id") == space_id and delete(record["id"], base_dir):
            gone += 1
    return gone


def review(record: dict[str, Any], space: dict[str, Any] | None) -> list[str]:
    """Why a Space correction needs review: its saved files differ from the Space's files now."""
    if not record.get("space_id") or space is None:
        return []
    version = current(record)
    live = {s.get("name"): s for s in space.get("sources", [])}
    reasons = []
    for source in version["sources"]:
        now = live.get(source["name"])
        if now is None:
            reasons.append(f"{source['name']} was removed from this Space.")
        elif [_fingerprint(p) for p in now.get("pages") or []] != [_fingerprint(p) for p in source["pages"]]:
            note = f"{source['name']} changed in this Space after this check was saved."
            ex = version.get("excerpt")
            if ex and ex["source"] == source["name"]:
                pages = now.get("pages") or []
                page = pages[ex["page"] - 1] if 1 <= ex["page"] <= len(pages) else ""
                if _norm(ex["text"]) not in _norm(page):
                    note += " The linked passage is no longer there."
            reasons.append(note)
    return reasons


def card(report: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    from vulcaris import report_card

    by_rev = {v["revision"]: v for v in record["versions"]}
    version = by_rev.get(report.get("correction_revision"))
    latest = current(record)
    built = report_card.build(report, case=case_for_version(version or latest),
                              case_name="Correction: " + (version or latest)["field"])
    stale = version is None or version["revision"] != latest["revision"]
    built["correction_version"] = version["version"] if version else None
    if stale:
        built["stale"] = True
        built["next_action"] = "Run the check again. The correct answer or the comparison changed after this run."
        built["evidence"] += (f" Scored against version {version['version']}, so it does not apply to the current "
                              f"check (version {latest['version']})." if version else
                              " Scored against a version that no longer exists.")
    if version and not report.get("truncated") and str(report.get("answer") or "").strip():
        built["explanation"] = explain(report.get("answer"), version)
    return built


def run_cards(record: dict[str, Any], base_dir: Path | None = None) -> list[dict[str, Any]]:
    from vulcaris.eval_coding import list_eval_reports

    return [card(r, record) for r in list_eval_reports(runs_dir(record["id"], base_dir))[:20]]


def view(record: dict[str, Any], space: dict[str, Any] | None = None, base_dir: Path | None = None,
         runs: bool = True) -> dict[str, Any]:
    from vulcaris import report_card

    version = current(record)
    out = {
        "id": record["id"], "space_id": record.get("space_id"), "case_id": PREFIX + record["id"],
        "version": version["version"], "question": version["question"], "field": version["field"],
        "expected": version["expected"], "wrong": version.get("wrong") or "", "rule": version["rule"],
        "rule_label": RULES[version["rule"]], "excerpt": version.get("excerpt"),
        "files": [s["name"] for s in version["sources"]], "approved_at": version["approved_at"],
        "created_at": record.get("created_at"), "review": review(record, space),
        "history": [{"version": v["version"], "approved_at": v["approved_at"], "expected": v["expected"],
                     "rule_label": RULES.get(v["rule"], v["rule"]), "field": v["field"]}
                    for v in reversed(record["versions"])],
        "model_prompt": model_prompt(version),
    }
    if runs:
        cards = run_cards(record, base_dir)
        out["runs"] = cards
        latest: dict[str, dict[str, Any]] = {}
        for c in cards:
            if not c.get("stale") and c.get("model_id") and c["model_id"] not in latest:
                latest[c["model_id"]] = c
        pair = list(latest.values())[:2]
        out["comparison"] = report_card.compare(*pair) if len(pair) == 2 else None
    return out


def model_prompt(version: dict[str, Any]) -> str:
    """What the model receives, as run_vision_eval builds it, without the file text."""
    files = "".join(f"\n[Source: {s['name']}, p. {i}] …"
                    for s in version["sources"] for i in range(1, len(s["pages"]) + 1))
    return (version["question"] + "\nReturn only a JSON object with these keys: " + json.dumps([version["field"]])
            + ". Return every value as a string. Use the supplied evidence." + files)


def listing(space_id: str | None, space: dict[str, Any] | None = None,
            base_dir: Path | None = None) -> list[dict[str, Any]]:
    return [view(r, space, base_dir, runs=False) for r in records(base_dir) if r.get("space_id") == space_id]
