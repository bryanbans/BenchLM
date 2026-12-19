"""Turn a plain description of a job into an assistant plan the owner reviews before anything is created.

The plan is built on this PC from fixed rules, so it works before a model is installed and gives the
same plan for the same words. Every choice carries the words that led to it, and the owner can change
each one. Creating the assistant makes an ordinary Private Space; nothing here sends text anywhere.
"""

from __future__ import annotations

import re
from typing import Any

MAX_REQUEST = 600

# Each job maps to an existing Space preset. Weights favour specific words over general ones.
JOBS: dict[str, dict[str, Any]] = {
    "checklist": {
        "label": "Checklist assistant", "preset": "gaps", "workload": "chat",
        "words": {"procedure": 3, "procedures": 3, "sop": 3, "sops": 3, "checklist": 3, "compliance": 3,
                  "audit": 3, "inspection": 3, "policy": 2, "policies": 2, "rules": 2, "manual": 2,
                  "process": 2, "steps": 1, "missing": 2, "ticket": 2, "tickets": 2, "order": 1, "orders": 1,
                  "check": 1, "against": 1, "requirements": 2, "safety": 2, "flag": 2, "risky": 2,
                  "risk": 2, "risks": 2, "clause": 2, "clauses": 2, "review": 1},
        "job": "Check work against the owner's procedures and rules, list what is missing or conflicts, "
               "and turn the result into a short checklist.",
        "starters": ["Which steps in {topic} are missing or unclear?",
                     "Turn {topic} into a checklist for today.",
                     "Where do the files contradict each other?"],
    },
    "questions": {
        "label": "Appointment prep", "preset": "questions", "workload": "chat",
        "words": {"appointment": 3, "doctor": 3, "lawyer": 3, "lease": 3, "benefits": 3, "insurance": 3,
                  "contract": 2, "interview": 2, "meeting": 2, "questions": 2, "bill": 2, "bills": 2,
                  "landlord": 3, "claim": 2, "prepare": 1, "figures": 2},
        "job": "Help the owner prepare: pull out the figures, dates and terms that matter, and write the "
               "questions to ask, each linked to where it came from.",
        "starters": ["What questions should I ask about {topic}?",
                     "List every date, amount and deadline in {topic}.",
                     "What is unclear or missing that I should confirm?"],
    },
    "tutor": {
        "label": "Study coach", "preset": "tutor", "workload": "chat",
        "words": {"study": 3, "quiz": 3, "learn": 3, "learning": 2, "exam": 3, "exams": 3, "flashcards": 3,
                  "course": 2, "class": 2, "lecture": 2, "lectures": 2, "homework": 3, "revise": 3,
                  "revision": 3, "teach": 2, "test": 1, "student": 2, "practice": 2},
        "job": "Teach from the owner's notes one step at a time, quiz them, and correct answers with a "
               "reference to the note it comes from.",
        "starters": ["Quiz me on {topic}, one question at a time.",
                     "Explain the hardest idea in {topic} simply.",
                     "Make five flashcards from {topic}."],
    },
    "coding": {
        "label": "Coding helper", "preset": "coding", "workload": "coding",
        "words": {"code": 3, "coding": 3, "script": 3, "scripts": 3, "python": 3, "javascript": 3,
                  "typescript": 3, "program": 2, "programming": 3, "bug": 3, "bugs": 3, "function": 2,
                  "sql": 3, "api": 2, "debug": 3, "refactor": 3, "powershell": 3, "regex": 3},
        "job": "Write, explain and fix code. Prefer small, working examples and say what to run to check them.",
        "starters": ["{Goal}. Start with a small working version.",
                     "Explain what this code does and how to test it.",
                     "Find the bug in the code I paste next."],
    },
    "vision": {
        "label": "Image and scan reader", "preset": "vision", "workload": "vision",
        "words": {"photo": 3, "photos": 3, "picture": 3, "pictures": 3, "image": 3, "images": 3, "scan": 3,
                  "scans": 3, "scanned": 3, "screenshot": 3, "screenshots": 3, "receipt": 3,
                  "receipts": 3, "handwriting": 3, "handwritten": 3, "diagram": 2},
        "job": "Read images and scans carefully, copy text exactly, and say when something is unreadable.",
        "starters": ["What does this scan say? Copy the text exactly.",
                     "List the items and totals on this receipt.",
                     "What is unclear or unreadable in this image?"],
    },
    "writing": {
        "label": "Writing helper", "preset": "general", "workload": "chat",
        "words": {"write": 2, "draft": 3, "drafts": 3, "email": 3, "emails": 3, "letter": 3, "letters": 3,
                  "reply": 2, "replies": 2, "rewrite": 3, "proofread": 3, "edit": 2, "tone": 2, "post": 1,
                  "newsletter": 3, "proposal": 2, "cover": 1},
        "job": "Draft and improve writing in the owner's voice. Keep facts from their files and mark anything "
               "they need to fill in.",
        "starters": ["Draft a reply about {topic}.",
                     "Make this clearer and shorter.",
                     "Write a first draft from my notes."],
    },
    "summary": {
        "label": "Summary assistant", "preset": "concise", "workload": "chat",
        "words": {"summarize": 3, "summarise": 3, "summary": 3, "summaries": 3, "digest": 3, "recap": 3,
                  "changed": 2, "changes": 1, "update": 1, "updates": 2, "report": 2, "reports": 2,
                  "overview": 2, "highlights": 2, "progress": 2},
        "job": "Summarize the owner's files: what matters, what changed and what needs attention, with the "
               "file each point comes from.",
        "starters": ["Summarize {topic} in five points.",
                     "What changed since the last version?",
                     "What needs my attention this week?"],
    },
}
JOBS["lookup"] = {
    "label": "Answers from your files", "preset": "general", "workload": "chat",
    "words": {"answer": 2, "answers": 2, "find": 2, "search": 2, "lookup": 2, "look": 1, "where": 1,
              "faq": 3, "reference": 2},
    "job": "Answer questions from the owner's files and point to the passage each answer comes from.",
    "starters": ["What does {topic} say about this?", "Where in {topic} is this covered?",
                 "What does {topic} not cover?"],
}
GENERAL = {"label": "Everyday assistant", "preset": "general", "workload": "chat",
           "job": "Help with everyday questions and tasks. Be clear and practical.",
           "starters": ["{Goal}.", "Explain this to me simply.", "What should I do first?"]}
ORDER = ("vision", "coding", "tutor", "questions", "checklist", "summary", "writing", "lookup")

# Reference documents first: when several are named, the assistant is named after the one it relies on.
FILE_NOUNS = ("procedures", "procedure", "sops", "sop", "handbook", "manual", "manuals", "policies", "policy",
              "notes", "contracts", "contract", "lease", "slides", "transcripts", "minutes", "documents",
              "document", "docs", "files", "file", "reports", "report", "pdfs", "pdf", "spreadsheets",
              "spreadsheet", "records", "statements", "ledger", "paperwork", "emails", "invoices", "tickets")
# Pictures name an image assistant but are attached in chat, so they never make files required.
MEDIA_NOUNS = ("receipts", "receipt", "invoices", "bills", "forms", "scans", "screenshots", "photos", "images",
               "pictures", "diagrams", "charts")
STRICT = re.compile(r"\b(only (?:use|from|based on|using)|just (?:use|from)|quote|quotes|cite|citations?|"
                    r"exact(?:ly)? (?:wording|words|text)|never (?:guess|make up|invent)|don'?t (?:guess|make up)|"
                    r"word for word|legal|compliance|audit|regulat\w*)\b", re.I)
PRIVATE = re.compile(r"\b(private|confidential|sensitive|client|clients|patient|patients|medical|health|salary|"
                     r"salaries|payroll|ledger|bank|tax|taxes|finances?|financial|ssn|personal)\b", re.I)
VERBS = {"send", "sends", "sent", "get", "gets", "have", "has", "use", "uses", "keep", "keeps", "write", "writes",
         "need", "needs", "make", "makes", "check", "checks", "read", "reads", "review", "reviews", "is", "are",
         "was", "were", "give", "gives", "share", "shares", "upload", "attach", "store", "save", "saves"}
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
STOP = {"the", "a", "an", "my", "our", "your", "their", "all", "any", "some", "new", "old", "these", "those",
        "this", "that", "of", "and", "or", "to", "for", "with", "in", "on", "from", "every", "each"}


def _clean(text: Any) -> str:
    value = " ".join(str(text or "").split())
    if not value:
        raise ValueError("Describe what you want your assistant to help with.")
    if len(value) > MAX_REQUEST:
        raise ValueError(f"Keep the description under {MAX_REQUEST} characters.")
    return value


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def _job(words: list[str]) -> tuple[str | None, list[str]]:
    scores: dict[str, int] = {}
    hits: dict[str, list[str]] = {}
    for key in ORDER:
        for word in words:
            weight = JOBS[key]["words"].get(word)
            if weight:
                scores[key] = scores.get(key, 0) + weight
                if word not in hits.setdefault(key, []):
                    hits[key].append(word)
    if not scores:
        return None, []
    best = max(ORDER, key=lambda k: (scores.get(k, 0), -ORDER.index(k)))
    return (best, hits[best]) if scores[best] >= 2 else (None, [])


def _topic(text: str, pool: tuple[str, ...] = FILE_NOUNS) -> tuple[str | None, str | None, str]:
    """The owner's own name for their files, such as "shop procedures" or "biology notes"."""
    nouns = "|".join(pool)
    found = list(re.finditer(rf"\b(my|our|the|their)\s+((?:[a-z0-9&'-]+\s+){{0,2}}?)({nouns})\b", text, re.I))
    if not found:
        return None, None, "my"
    match = min(found, key=lambda m: pool.index(m.group(3).lower()))
    owner = {"my": "my", "our": "our"}.get(match.group(1).lower(), "the")
    lead = [w for w in match.group(2).split() if w.lower() not in STOP]
    if any(w.lower() in VERBS for w in lead):
        lead = []
    noun = match.group(3).lower()
    phrase = " ".join(lead + [noun])
    return phrase, noun, owner


def _schedule(text: str) -> dict[str, Any] | None:
    low = text.lower()
    day = next((i for i, d in enumerate(DAYS) if re.search(rf"\b(?:every|each|on)\s+{d}s?\b|\b{d}s\b", low)), None)
    if day is not None:
        kind = "weekly"
    elif re.search(r"\b(?:every|each)\s+(?:weekday|work ?day|business day)s?\b|\bweekdays\b", low):
        kind = "weekdays"
    elif re.search(r"\b(?:every|each)\s+(?:day|morning|evening|night)\b|\bdaily\b|\bevery morning\b", low):
        kind = "daily"
    elif re.search(r"\b(?:every|each)\s+week\b|\bweekly\b|\bonce a week\b", low):
        kind, day = "weekly", 0
    else:
        return None
    time = "09:00"
    clock = re.search(r"\bat\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?", low)
    if clock:
        hour, minute = int(clock.group(1)), int(clock.group(2) or 0)
        suffix = (clock.group(3) or "").replace(".", "")
        if suffix == "pm" and hour < 12:
            hour += 12
        if suffix == "am" and hour == 12:
            hour = 0
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            time = f"{hour:02d}:{minute:02d}"
    elif re.search(r"\b(?:evening|night)\b", low):
        time = "18:00"
    return {"schedule": kind, "day": day if day is not None else 0, "time": time}


def _schedule_text(spec: dict[str, Any]) -> str:
    when = {"daily": "Every day", "weekdays": "Every weekday",
            "weekly": f"Every {DAYS[spec['day']].capitalize()}"}[spec["schedule"]]
    return f"{when} at {spec['time']}"


def plan(request: Any) -> dict[str, Any]:
    text = _clean(request)
    words = _words(text)
    key, hits = _job(words)
    job = JOBS[key] if key else GENERAL
    topic, noun, owner = _topic(text)
    mentions_files = noun is not None or any(w in FILE_NOUNS for w in words)
    if key == "vision" and topic is None:
        topic, _, owner = _topic(text, MEDIA_NOUNS)
    needs_files = mentions_files or key in ("checklist", "questions", "tutor", "summary")
    strict = STRICT.search(text)
    private = PRIVATE.search(text)
    if strict and needs_files:
        mode, mode_why = "Strict", f"You said \u201c{strict.group(0)}\u201d, so answers come only from your files, with quotes."
    elif needs_files:
        mode, mode_why = "Grounded", "Answers use your files and show which file each point comes from."
    else:
        mode, mode_why = "General", "No files are needed, so it answers like an everyday assistant."
    schedule = _schedule(text) if needs_files else None
    label = job["label"]
    named = topic if topic and topic not in ("files", "file", "documents", "document", "docs", "pdfs", "pdf") else None
    name = (named[:1].upper() + named[1:] + " \u00b7 " + label) if named else label
    instructions = [f"The owner's goal, in their words: \u201c{text}\u201d", job["job"]]
    if mode == "Strict":
        instructions.append("Answer only from the supplied files. Quote the passage you rely on. If the files "
                            "do not answer the question, say so instead of guessing.")
    elif needs_files:
        instructions.append("Name the file and page for every fact from the owner's files. Say when the files "
                            "do not cover something.")
    instructions.append("Keep answers short and practical. Ask one question when the request is unclear.")
    fill = f"{owner} {topic}" if topic else "my files"
    goal = re.sub(r"^(?:i want (?:to|it to)|help me|i need (?:to|help)|please)\s+", "", text, flags=re.I).rstrip(".")
    goal = goal[:1].upper() + goal[1:120]
    starters = [s.format(topic=fill, Goal=goal) for s in job["starters"]]
    reasons = {
        "job": ("You mentioned " + ", ".join("\u201c" + h + "\u201d" for h in hits[:3]) + "." if hits
                else "Nothing pointed to a specific kind of task, so it starts as an everyday assistant."),
        "files": (f"You mentioned {'the' if owner == 'the' else 'your'} {topic}." if topic and mentions_files
                  else "You mentioned files." if mentions_files
                  else "This kind of task works best with your own files." if needs_files
                  else "Add images or scans now, or attach them in chat later." if key == "vision"
                  else "Not needed. You can still add files later."),
        "mode": mode_why,
    }
    result = {
        "request": text, "job": key or "general", "label": label, "name": name[:100], "preset": job["preset"],
        "workload": job["workload"], "answer_mode": mode, "needs_files": needs_files,
        "files_label": topic, "instructions": "\n\n".join(instructions)[:4000], "starters": starters,
        "schedule": schedule, "schedule_text": _schedule_text(schedule) if schedule else None,
        "private": bool(private), "reasons": reasons,
    }
    if schedule:
        reasons["schedule"] = (f"You asked for it {_schedule_text(schedule).lower()}. Vulcaris prepares a report "
                               "from your files and waits for you to review it.")
    if private:
        reasons["private"] = (f"You mentioned \u201c{private.group(0)}\u201d. Your files and answers stay on this PC. "
                              "Offline Lock also blocks all network access while you work.")
    return result


def workflow_spec(result: dict[str, Any], space_id: str, model: str) -> dict[str, Any]:
    """A scheduled report for this assistant, reviewed before use."""
    spec = result.get("schedule")
    if not spec:
        raise ValueError("This assistant has no schedule.")
    return {"name": result["name"][:80], "instructions": result["instructions"][:2000], "space": space_id,
            "model": model, "schedule": spec["schedule"], "day": spec["day"], "time": spec["time"],
            "policy": "review", "passages": 6, "tokens": 768, "seconds": 180, "keep": 12,
            "compare": result["job"] == "summary", "folder": False}
