"""Owner decisions inside a Private Space.

A decision is a rule the owner wrote, linked to the exact passages it relies on or
overrides. Each link keeps a fingerprint of its page. If a linked source is removed or
its text changes, the decision needs review and stops being offered to the model as
current. Model suggestions stay separate until the owner rewrites and approves them.
"""

from __future__ import annotations

import hashlib
import threading
import time
from typing import Any
from uuid import uuid4

from vulcaris.spaces import _atomic_write_json, _safe_space_id, _space_json_path, load_space

STATUSES = ("draft", "suggested", "approved", "retired")
ROLES = ("relied_on", "overridden")
MAX_DECISIONS = 200
_lock = threading.Lock()


def _norm(text: str) -> str:
    return " ".join(str(text or "").split()).casefold()


def _fingerprint(text: str) -> str:
    return hashlib.sha256(" ".join(str(text or "").split()).encode("utf-8")).hexdigest()[:16]


def _page(space: dict[str, Any], name: str, page: int) -> str | None:
    source = next((s for s in space.get("sources", []) if s.get("name") == name), None)
    pages = (source or {}).get("pages") or []
    return pages[page - 1] if source and source.get("kind") == "document" and 1 <= page <= len(pages) else None


def _evidence(space: dict[str, Any], raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or not 1 <= len(raw) <= 12:
        raise ValueError("Link between one and twelve passages from this Space.")
    out = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Invalid passage.")
        name = str(item.get("source") or "")
        try:
            page = int(item.get("page") or 1)
        except (TypeError, ValueError):
            raise ValueError("Choose a page number.") from None
        excerpt = " ".join(str(item.get("excerpt") or "").split())[:1200]
        role = item.get("role") if item.get("role") in ROLES else "relied_on"
        text = _page(space, name, page)
        if text is None:
            raise ValueError(f"{name or 'That file'} page {page} is not a text page in this Space.")
        if len(excerpt) < 8 or _norm(excerpt) not in _norm(text):
            raise ValueError(f"Copy the passage exactly from {name} page {page}. Vulcaris could not find it there.")
        out.append({"source": name, "page": page, "excerpt": excerpt, "role": role,
                    "fingerprint": _fingerprint(text)})
    return out


def review(space: dict[str, Any], decision: dict[str, Any]) -> list[str]:
    """Why a decision needs another look today. Empty means its passages are unchanged."""
    reasons = []
    names = {s.get("name") for s in space.get("sources", [])}
    for link in decision.get("evidence", []):
        where = f"{link['source']} page {link['page']}"
        if link["source"] not in names:
            reasons.append(f"{link['source']} was removed from this Space.")
            continue
        text = _page(space, link["source"], link["page"])
        if text is None:
            reasons.append(f"{where} no longer exists.")
        elif _fingerprint(text) != link["fingerprint"]:
            reasons.append(f"{where} changed." + ("" if _norm(link["excerpt"]) in _norm(text)
                                                  else " The linked passage is no longer there."))
    return reasons


def view(space: dict[str, Any]) -> list[dict[str, Any]]:
    """Decisions with their current review state, newest first."""
    rows = []
    for order, d in enumerate(space.get("decisions", [])):
        reasons = review(space, d) if d.get("status") != "retired" else []
        rows.append((d.get("updated_at", 0), order,
                     {**d, "review": reasons, "current": d.get("status") == "approved" and not reasons}))
    # Clock ticks can tie on fast machines. A later entry in the record is the newer one.
    return [row for *_, row in sorted(rows, key=lambda r: r[:2], reverse=True)]


def _save(space: dict[str, Any], base_dir) -> dict[str, Any]:
    space["updated_at"] = round(time.time(), 2)
    _atomic_write_json(_space_json_path(space["id"], base_dir), space)
    return {**space, "decisions": view(space)}


def _load(space_id: str, base_dir) -> dict[str, Any]:
    space = load_space(_safe_space_id(space_id), base_dir)
    if not space:
        raise ValueError("Space not found.")
    return space


def _label(space: dict[str, Any]) -> str:
    used = {d.get("label") for d in space.get("decisions", [])}
    n = 1
    while f"D-{n}" in used:
        n += 1
    return f"D-{n}"


def _rule(text: Any, field: str = "rule") -> str:
    clean = " ".join(str(text or "").split())
    if not 4 <= len(clean) <= 1000:
        raise ValueError("Write the rule in your own words, up to 1,000 characters." if field == "rule"
                         else "Keep the rationale under 1,000 characters.")
    return clean


def add(space_id: str, *, rule: str, evidence: list, rationale: str = "", suggested: bool = False,
        base_dir=None) -> dict[str, Any]:
    with _lock:
        space = _load(space_id, base_dir)
        decisions = space.setdefault("decisions", [])
        if len(decisions) >= MAX_DECISIONS:
            raise ValueError(f"A Space can hold up to {MAX_DECISIONS} decisions.")
        now = round(time.time(), 2)
        status = "suggested" if suggested else "draft"
        entry = {
            "id": f"dec_{uuid4().hex[:10]}", "label": _label(space), "rule": _rule(rule),
            "rationale": " ".join(str(rationale or "").split())[:1000],
            "origin": "model" if suggested else "owner", "status": status,
            "evidence": _evidence(space, evidence) if evidence or not suggested else [],
            "created_at": now, "updated_at": now,
            "history": [{"at": now, "status": status, "note": "Suggested by the model" if suggested else "Recorded"}],
        }
        decisions.append(entry)
        return _save(space, base_dir)


def update(space_id: str, decision_id: str, action: str, *, rule: str | None = None,
           rationale: str | None = None, evidence: list | None = None, base_dir=None) -> dict[str, Any]:
    with _lock:
        space = _load(space_id, base_dir)
        d = next((x for x in space.get("decisions", []) if x.get("id") == decision_id), None)
        if d is None:
            raise ValueError("Decision not found.")
        now = round(time.time(), 2)
        prior = {"at": now, "previous_rule": d["rule"], "previous_rationale": d.get("rationale", ""),
                 "previous_evidence": d.get("evidence", [])}
        if action == "delete":
            space["decisions"] = [x for x in space["decisions"] if x is not d]
            return _save(space, base_dir)
        if action == "retire":
            if d["status"] == "retired":
                raise ValueError("This decision is already retired.")
            d["status"] = "retired"
            d["history"].append({**prior, "status": "retired", "note": "Retired by the owner"})
        elif action in ("revise", "approve"):
            flagged = review(space, d)
            if rule is not None:
                d["rule"] = _rule(rule)
            if rationale is not None:
                d["rationale"] = " ".join(str(rationale).split())[:1000]
            if evidence is not None:
                d["evidence"] = _evidence(space, evidence)
            if action == "approve":
                if not d.get("evidence"):
                    raise ValueError("Link at least one passage before approving.")
                if d["origin"] == "model" and rule is None:
                    raise ValueError("Rewrite the suggested rule in your own words before approving it.")
                still = review(space, d)
                if still:
                    # Re-approval confirms the owner read the changed pages. The passage must still exist.
                    if any("no longer" in r or "removed" in r for r in still) and evidence is None:
                        raise ValueError("A linked passage is gone. Link the current passage before approving.")
                    for link in d["evidence"]:
                        link["fingerprint"] = _fingerprint(_page(space, link["source"], link["page"]) or "")
                d["status"] = "approved"
                if d["origin"] == "model":
                    d["origin"] = "owner"
                    d["suggested_by_model"] = True
                note = "Approved by the owner" + (" after review: " + " ".join(flagged) if flagged else "")
            else:
                if d["status"] == "approved":
                    d["status"] = "draft"
                note = "Revised by the owner. Approve again to use it."
            d["history"].append({**prior, "status": d["status"], "note": note})
        else:
            raise ValueError("Unknown decision action.")
        d["updated_at"] = now
        d["revision"] = int(d.get("revision") or 0) + 1
        return _save(space, base_dir)


def prompt_block(space: dict[str, Any]) -> dict[str, Any] | None:
    """Approved, unchanged decisions as a citable context page. Others are withheld and listed."""
    rows = view(space)
    current = [d for d in rows if d["current"]]
    held = [d["label"] for d in rows if d.get("status") == "approved" and d["review"]]
    if not current:
        return None
    lines = ["The owner of these files approved the decisions below. Follow them. They override any conflicting "
             "passage in the files. End every instruction or verdict that applies a decision with its tag, "
             "for example [Decision D-1]."]
    for d in sorted(current, key=lambda x: int(x["label"].split("-")[1])):
        relied = [f"{e['source']} p. {e['page']}" for e in d["evidence"] if e["role"] == "relied_on"]
        over = [f"{e['source']} p. {e['page']}" for e in d["evidence"] if e["role"] == "overridden"]
        line = f"{d['label']}: {d['rule']}"
        if relied:
            line += f" Based on {', '.join(relied)}."
        if over:
            line += f" Overrides {', '.join(over)}."
        lines.append(line)
    return {"name": "Owner decisions", "page": 1, "text": "\n".join(lines), "decisions": [d["label"] for d in current],
            "withheld": held}
