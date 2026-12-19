"""Staff copies: a checklist the owner reviews before staff see it.

The owner view links each instruction to the decision behind it. The staff copy holds only
the included instructions and the rule text of linked decisions. It leaves out rationales,
history, source excerpts, private file names and amounts found in files the owner marks as
private. A staff copy can be handed out only after the owner approves it, and it needs
review again when a linked decision changes or stops being current.
"""

from __future__ import annotations

import re
import threading
import time
from typing import Any
from uuid import uuid4

from vulcaris import decisions
from vulcaris.spaces import _atomic_write_json, _safe_space_id, _space_json_path, load_space

MAX_COPIES = 20
MAX_LINES = 80
WITHHELD = "[withheld]"
_lock = threading.Lock()

_TAG = re.compile(r"\s*\[Decision\s+(D-\d+)\]", re.I)
_SOURCE = re.compile(r"\s*\[(?:Source:[^\]\n]*|D\d+P\d+)\]")
_NUMBER = r"(?<![\w.\-/,])\d+(?:,\d{3})*(?:\.\d+)?(?![\w\-/]|,\d)"
_MONEY = re.compile(r"(?:[$€£]\s?\d+(?:,\d{3})*(?:\.\d+)?|\b\d+(?:,\d{3})*(?:\.\d+)?\s?(?:USD|EUR|GBP|dollars?)\b)", re.I)
_BULLET = re.compile(r"^\s*(?:[-*•]\s+|\d+[.)]\s+|\[[ xX]\]\s+)+")


def private_sources(space: dict[str, Any]) -> list[str]:
    names = {s.get("name") for s in space.get("sources", [])}
    return [n for n in space.get("staff_private", []) if n in names]


def _private_numbers(space: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    private = set(private_sources(space))
    for src in space.get("sources", []):
        if src.get("name") in private:
            table = str(src.get("name", "")).lower().endswith((".csv", ".tsv"))
            for page in src.get("pages") or []:
                for line in page.splitlines():
                    for cell in (re.split(r"[,;\t]", line) if table else [line]):
                        out.update(n.replace(",", "") for n in re.findall(_NUMBER, cell))
    return out


def mask(space: dict[str, Any], text: str) -> tuple[str, list[str]]:
    """Remove what staff should not see from one line. Returns the text and what was removed."""
    removed: list[str] = []
    private = private_sources(space)

    def cite(m: re.Match) -> str:
        token = m.group(0)
        if any(name in token for name in private):
            removed.append("private file reference")
        return ""

    line = _SOURCE.sub(cite, text)
    if _MONEY.search(line):
        removed.append("amount")
        line = _MONEY.sub(WITHHELD, line)
    numbers = _private_numbers(space)
    if numbers:
        def number(m: re.Match) -> str:
            if m.group(0).replace(",", "") in numbers:
                removed.append("value from a private file")
                return WITHHELD
            return m.group(0)
        line = re.sub(_NUMBER, number, line)
    for name in private:
        if name in line:
            removed.append("private file name")
            line = line.replace(name, "a private file")
    return " ".join(line.split()), sorted(set(removed))


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", str(text).casefold()) if len(w) > 2]


def overridden_by(current: dict[str, dict[str, Any]], text: str) -> list[str]:
    """Current decisions whose overridden passage this line repeats (80% of its words, in any order)."""
    have = set(_words(text))
    hits = []
    for label, d in current.items():
        if not d.get("current"):
            continue
        for e in d.get("evidence", []):
            need = set(_words(e["excerpt"]))
            if e.get("role") == "overridden" and need and len(need & have) / len(need) >= 0.8:
                hits.append(label)
                break
    return hits


def _lines(text: str, labels: set[str]) -> list[dict[str, Any]]:
    rows = []
    for raw in str(text or "").splitlines():
        body = _BULLET.sub("", raw).strip().strip("*").strip()
        if not body or set(body) <= set("-=_#*|: "):
            continue
        tags = [t.upper() for t in _TAG.findall(body)]
        body = _TAG.sub("", body).strip()
        if not body:
            continue
        rows.append({"id": uuid4().hex[:8], "text": body[:600], "include": True,
                     "decision": next((t for t in tags if t in labels), None)})
        if len(rows) >= MAX_LINES:
            break
    return rows


def view(space: dict[str, Any]) -> list[dict[str, Any]]:
    """Staff copies with their review state, owner view and staff preview, newest first."""
    current = {d["label"]: d for d in decisions.view(space)}
    out = []
    for copy in reversed(space.get("staff_copies", [])):
        lines, problems, used = [], [], []
        for row in copy["lines"]:
            staff_text, removed = mask(space, row["text"])
            d = current.get(row.get("decision") or "")
            state = None
            if row.get("decision"):
                if d is None:
                    state = f"{row['decision']} was deleted."
                elif not d["current"]:
                    state = f"{row['decision']} is not current ({'needs review' if d['review'] else d['status']})."
                elif copy.get("approved_at") and d.get("revision", 0) != copy.get("approved_revisions", {}).get(d["label"]):
                    state = f"{row['decision']} changed after this copy was approved."
            conflicts = overridden_by(current, row["text"])
            if conflicts:
                state = (state + " " if state else "") + (
                    f"This line repeats a passage that {', '.join(conflicts)} overrides. Edit it or leave it out.")
            if state and row["include"]:
                problems.append(state)
            if row["include"] and d and row["decision"] not in used:
                used.append(row["decision"])
            lines.append({**row, "staff_text": staff_text, "removed": removed, "decision_state": state,
                          "rule": d["rule"] if d else None})
        if copy.get("approved_at") and copy.get("private_seen") != private_sources(space):
            problems.append("The list of private files changed after approval.")
        approved = bool(copy.get("approved_at")) and not problems
        out.append({**copy, "lines": lines, "problems": problems, "ready": approved,
                    "status": "approved" if approved else ("needs_review" if copy.get("approved_at") else "draft"),
                    "rules": [{"label": k, "rule": current[k]["rule"]} for k in used],
                    "private_sources": private_sources(space),
                    "markdown": _markdown(copy, lines, [(k, current[k]["rule"]) for k in used])})
    return out


def _markdown(copy: dict[str, Any], lines: list[dict[str, Any]], rules: list[tuple[str, str]]) -> str:
    parts = [f"# {copy['title']}", ""]
    if copy.get("approved_at"):
        parts += [f"Reviewed by the owner on {time.strftime('%Y-%m-%d %H:%M', time.localtime(copy['approved_at']))}.", ""]
    for row in lines:
        if row["include"] and row["staff_text"]:
            parts.append(f"- [ ] {row['staff_text']}" + (f" (Rule {row['decision']})" if row.get("decision") else ""))
    if rules:
        parts += ["", "## Rules behind this checklist", ""] + [f"- **{k}** {r}" for k, r in rules]
    return "\n".join(parts).rstrip() + "\n"


def _load(space_id: str, base_dir) -> dict[str, Any]:
    space = load_space(_safe_space_id(space_id), base_dir)
    if not space:
        raise ValueError("Space not found.")
    return space


def _save(space: dict[str, Any], base_dir) -> dict[str, Any]:
    space["updated_at"] = round(time.time(), 2)
    _atomic_write_json(_space_json_path(space["id"], base_dir), space)
    return {**space, "decisions": decisions.view(space), "staff_copies": view(space)}


def _find(space: dict[str, Any], copy_id: str) -> dict[str, Any]:
    copy = next((c for c in space.get("staff_copies", []) if c.get("id") == copy_id), None)
    if copy is None:
        raise ValueError("Staff copy not found.")
    return copy


def act(space_id: str, action: str, payload: dict[str, Any], base_dir=None) -> dict[str, Any]:
    with _lock:
        space = _load(space_id, base_dir)
        copies = space.setdefault("staff_copies", [])
        now = round(time.time(), 2)
        if action == "private":
            names = {s.get("name") for s in space.get("sources", [])}
            chosen = payload.get("names")
            if not isinstance(chosen, list) or any(n not in names for n in chosen):
                raise ValueError("Choose files from this Space.")
            space["staff_private"] = sorted(set(chosen))
            return _save(space, base_dir)
        if action == "create":
            labels = {d["label"] for d in space.get("decisions", [])}
            lines = _lines(str(payload.get("text") or ""), labels)
            if not lines:
                raise ValueError("There are no instructions to put in a staff copy.")
            title = " ".join(str(payload.get("title") or "Staff checklist").split())[:120] or "Staff checklist"
            copies.append({"id": f"staff_{uuid4().hex[:10]}", "title": title, "lines": lines,
                           "created_at": now, "updated_at": now, "approved_at": None})
            del copies[:-MAX_COPIES]
            return _save(space, base_dir)
        copy = _find(space, str(payload.get("copy_id") or ""))
        if action == "delete":
            space["staff_copies"] = [c for c in copies if c is not copy]
        elif action == "update":
            labels = {d["label"] for d in space.get("decisions", [])}
            rows = payload.get("lines")
            if not isinstance(rows, list) or not rows or len(rows) > MAX_LINES:
                raise ValueError("Keep between one and eighty lines.")
            known = {r["id"]: r for r in copy["lines"]}
            new = []
            for r in rows:
                if not isinstance(r, dict):
                    raise ValueError("Invalid line.")
                text = " ".join(str(r.get("text") or "").split())[:600]
                dec = r.get("decision") or None
                if dec is not None and dec not in labels:
                    raise ValueError(f"{dec} is not a decision in this Space.")
                if text:
                    new.append({"id": r.get("id") if r.get("id") in known else uuid4().hex[:8],
                                "text": text, "include": r.get("include") is not False, "decision": dec})
            if not new:
                raise ValueError("Keep at least one line.")
            if payload.get("title"):
                copy["title"] = " ".join(str(payload["title"]).split())[:120]
            copy["lines"], copy["approved_at"], copy["updated_at"] = new, None, now
        elif action == "approve":
            if payload.get("reviewed") is not True:
                raise ValueError("Confirm you read every line of the staff preview first.")
            shown = next(v for v in view(space) if v["id"] == copy["id"])
            blocking = [row["decision_state"] for row in shown["lines"] if row["include"] and row["decision_state"]]
            if blocking:
                raise ValueError(" ".join(blocking) + " Review the decision or unlink it first.")
            if not any(row["include"] and row["staff_text"] for row in shown["lines"]):
                raise ValueError("Include at least one line.")
            copy["approved_at"], copy["updated_at"] = now, now
            copy["private_seen"] = private_sources(space)
            copy["approved_revisions"] = {d["label"]: d.get("revision", 0) for d in space.get("decisions", [])}
        else:
            raise ValueError("Unknown staff copy action.")
        return _save(space, base_dir)


def export(space: dict[str, Any], copy_id: str) -> str:
    shown = next((v for v in view(space) if v["id"] == copy_id), None)
    if shown is None:
        raise ValueError("Staff copy not found.")
    if not shown["ready"]:
        raise ValueError("Approve this staff copy before handing it to staff."
                         + (" " + " ".join(shown["problems"]) if shown["problems"] else ""))
    return shown["markdown"]
