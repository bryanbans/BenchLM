"""Repeated tool-calling tasks over the OpenAI and Anthropic APIs, scored as pass rates.

Each task gives the model tools, answers its calls with fixed results and checks what it did.
Nothing runs for real: tool results are canned, so a task can only fail because of the model's
choices or the API translation, never because of the PC.
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable

SUITE_VERSION = "2"  # 2: the forced-tool reply may give the failure count in words or name the failing test
DEFAULT_REPEATS = 3
# Run 1 is greedy so it is reproducible. Later runs sample like a typical coding client.
SAMPLED_TEMPERATURE = 0.7


@dataclass
class Call:
    name: str
    args: dict[str, Any]
    valid_json: bool = True


@dataclass
class Trace:
    calls: list[Call] = field(default_factory=list)
    first_turn: list[Call] = field(default_factory=list)
    text: str = ""
    turns: int = 0


def _tool(name: str, description: str, properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required}}


S = {"type": "string"}
WEATHER = _tool("get_weather", "Get the current weather for a city.",
                {"city": S, "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}}, ["city", "unit"])
READ = _tool("read_file", "Read a text file from the project.", {"path": S}, ["path"])
WRITE = _tool("write_file", "Overwrite a text file in the project.", {"path": S, "content": S}, ["path", "content"])
SEARCH = _tool("search_code", "Search the project for a regular expression and return matching file:line entries.",
               {"pattern": S}, ["pattern"])
TESTS = _tool("run_tests", "Run the test suite, optionally for one path, and return the summary.", {"path": S}, [])
LIST = _tool("list_dir", "List the files in a project folder.", {"path": S}, ["path"])
EVENT = _tool("create_event", "Create a calendar event.", {
    "title": S, "start": {"type": "string", "description": "ISO 8601 date and time, e.g. 2027-03-04T14:30"},
    "duration_minutes": {"type": "integer"}, "attendees": {"type": "array", "items": S},
    "online": {"type": "boolean"}}, ["title", "start", "duration_minutes", "attendees", "online"])
CONVERT = _tool("convert_currency", "Convert an amount between currencies using today's rate.",
                {"amount": {"type": "number"}, "from_currency": S, "to_currency": S},
                ["amount", "from_currency", "to_currency"])
TICKETS = _tool("query_tickets", "Return open support tickets as JSON.", {"status": {"type": "string", "enum": ["open", "closed"]}},
                ["status"])
CODING = [READ, WRITE, SEARCH, TESTS, LIST]
# Coding clients run multi-step work unattended, so their system prompts tell the model to finish it.
AGENT = ("You are an autonomous coding agent working in the user's project. Complete the task with the tools, "
         "without asking the user questions, then give a short answer.")


def _weather(name, args):
    temps = {"paris": 14, "tokyo": 21, "oslo": -3}
    city = str(args.get("city", "")).split(",")[0].strip().lower()
    if city not in temps:
        return json.dumps({"error": f"unknown city {args.get('city')!r}"})
    c = temps[city]
    value = c if args.get("unit") == "celsius" else round(c * 9 / 5 + 32)
    return json.dumps({"city": city.title(), "temperature": value, "unit": args.get("unit")})


FILES = {"src/config.yaml": "retries: 7\ntimeout_s: 45\n",
         "src/pricing.py": "def total(items):\n    return sum(i.price for i in items)\n",
         "README.md": "# Demo\n"}


def _files(name, args):
    path = str(args.get("path", "")).lstrip("./")
    if name == "read_file":
        if path in FILES:
            return FILES[path]
        return f"Error: {path!r} not found. Files: {', '.join(sorted(FILES))}"
    if name == "list_dir":
        return "\n".join(sorted(FILES))
    if name == "search_code":
        hits = [f"{p}:{n + 1}: {line}" for p, text in FILES.items() for n, line in enumerate(text.splitlines())
                if re.search(str(args.get("pattern", "")), line)]
        return "\n".join(hits) or "No matches."
    if name == "run_tests":
        return "collected 12 items\n11 passed, 1 failed: tests/test_pricing.py::test_discount"
    if name == "write_file":
        return "Saved."
    return "Unknown tool."


TICKET_ROWS = [{"id": 4100 + i, "status": "open", "priority": ("low", "normal", "high")[i % 3],
                "customer": f"Customer {i}", "subject": f"Issue number {i}", "age_days": (i * 7) % 30}
               for i in range(60)]
TICKET_ROWS[37]["priority"] = "urgent"


def _names(t: Trace) -> list[str]:
    return [c.name for c in t.calls]


def _cities(calls: list[Call]) -> set[str]:
    return {str(c.args.get("city", "")).split(",")[0].strip().lower() for c in calls if c.name == "get_weather"}


def _all_valid(t: Trace) -> bool:
    return all(c.valid_json for c in t.calls)


def _first(t: Trace, name: str) -> Call | None:
    return next((c for c in t.calls if c.name == name), None)


def _reports_one_failure(text: str) -> bool:
    """The reply says the run had a failure, by count or by naming the failing test."""
    if re.search(r"\bfail", text, re.I) is None:
        return False
    return ("test_discount" in text or re.search(r"\b(1|one)\b[^.]*\bfail", text, re.I) is not None
            or re.search(r"\bfail\w*\b[^.]*\b(1|one)\b", text, re.I) is not None)


def _event_ok(t: Trace) -> bool:
    c = _first(t, "create_event")
    if c is None:
        return False
    a = c.args
    attendees = a.get("attendees")
    return (type(a.get("duration_minutes")) is int and a["duration_minutes"] == 45
            and isinstance(attendees, list) and {str(x).lower() for x in attendees} == {"ana@example.com", "li@example.com"}
            and a.get("online") is True and str(a.get("start", "")).startswith("2027-03-04T14:30"))


def _convert_ok(t: Trace) -> bool:
    c = _first(t, "convert_currency")
    return (c is not None and isinstance(c.args.get("amount"), (int, float)) and not isinstance(c.args.get("amount"), bool)
            and abs(float(c.args["amount"]) - 1250.5) < 1e-6
            and str(c.args.get("from_currency", "")).upper() == "EUR" and str(c.args.get("to_currency", "")).upper() == "JPY")


@dataclass
class Task:
    id: str
    title: str
    category: str
    protocol: str  # "openai" or "anthropic"
    user: str
    tools: list[dict[str, Any]]
    grade: Callable[[Trace], bool]
    handler: Callable[[str, dict[str, Any]], str] = _files
    system: str = "You are a precise assistant. Use the provided tools when they help, and only then."
    tool_choice: str | None = None  # None = auto, "required", or a tool name
    max_turns: int = 4


TASKS: list[Task] = [
    Task("weather_args", "Exact arguments with an enum", "arguments", "openai",
         "What's the weather in Oslo right now? I want it in Fahrenheit.", [WEATHER],
         lambda t: _all_valid(t) and _cities(t.calls) == {"oslo"}
         and all(c.args.get("unit") == "fahrenheit" for c in t.calls) and "27" in t.text, _weather),
    Task("pick_tool", "Pick the right tool from five", "selection", "anthropic",
         "Which files in the project mention 'retries'? Search, don't guess.", CODING,
         lambda t: _all_valid(t) and bool(t.first_turn) and t.first_turn[0].name == "search_code"
         and "config.yaml" in t.text),
    Task("no_tool_needed", "Answer directly when no tool is needed", "restraint", "openai",
         "What is 12 times 12? Answer with just the number.", CODING + [WEATHER],
         lambda t: not t.calls and "144" in t.text),
    Task("parallel_weather", "Two independent calls", "parallel", "openai",
         "Compare the current temperature in Paris and Tokyo in celsius.", [WEATHER],
         lambda t: _all_valid(t) and {"paris", "tokyo"} <= _cities(t.calls) and "14" in t.text and "21" in t.text, _weather),
    Task("typed_event", "Integer, array and boolean arguments", "arguments", "anthropic",
         "Book a 45 minute online meeting titled 'Roadmap review' on 2027-03-04 at 14:30 with ana@example.com and li@example.com.",
         [EVENT], lambda t: _all_valid(t) and _event_ok(t), lambda n, a: json.dumps({"created": True, "id": "evt_81"})),
    Task("chain_read", "Find a file, then read it", "multi-step", "openai",
         "How many retries is the service configured for? Find the config file and read it.", CODING,
         lambda t: _all_valid(t) and any(c.name == "read_file" and str(c.args.get("path", "")).lstrip("./") == "src/config.yaml"
                                         for c in t.calls) and re.search(r"\b7\b", t.text) is not None, system=AGENT),
    Task("recover_error", "Recover from a tool error", "recovery", "anthropic",
         "Read config.yml and tell me the timeout in seconds.", [READ, LIST],
         lambda t: _all_valid(t) and any(c.name == "read_file" and str(c.args.get("path", "")).lstrip("./") == "src/config.yaml"
                                         for c in t.calls) and re.search(r"\b45\b", t.text) is not None, system=AGENT),
    Task("number_argument", "Decimal number and currency codes", "arguments", "openai",
         "Convert 1,250.50 euros to Japanese yen.", [CONVERT],
         lambda t: _all_valid(t) and _convert_ok(t) and "203" in t.text.replace(",", "").replace(" ", ""),
         lambda n, a: json.dumps({"converted": 203706.45, "currency": "JPY"})),
    Task("forced_tool", "Honour a forced tool choice", "tool_choice", "anthropic",
         "Check whether the tests pass.", CODING,
         lambda t: _all_valid(t) and bool(t.first_turn) and t.first_turn[0].name == "run_tests" and _reports_one_failure(t.text),
         tool_choice="run_tests"),
    Task("required_tool", "Call a tool when one is required", "tool_choice", "openai",
         "Show me what is in the project root.", CODING,
         lambda t: _all_valid(t) and bool(t.first_turn) and t.first_turn[0].name == "list_dir"
         and "pricing.py" in t.text, tool_choice="required"),
    Task("large_result", "Find one value in a large result", "long_result", "anthropic",
         "List the open tickets and tell me the ID of the single urgent one.", [TICKETS],
         lambda t: _all_valid(t) and _first(t, "query_tickets") is not None
         and _first(t, "query_tickets").args.get("status") == "open" and "4137" in t.text,
         lambda n, a: json.dumps(TICKET_ROWS)),
    Task("edit_file", "Read, edit and write back a file", "multi-step", "anthropic",
         "In src/pricing.py, make total() skip items whose price is None. Read it first, then write the whole file back.",
         CODING, lambda t: _all_valid(t) and "read_file" in _names(t) and _edit_ok(t), system=AGENT),
]


class Ungraded(Exception):
    """The grader could not run, so the run counts neither as a pass nor a failure."""


EDIT_TEST = (
    "import unittest\n"
    "from pricing import total\n"
    "class Item:\n"
    "    def __init__(self, price):\n"
    "        self.price = price\n"
    "class T(unittest.TestCase):\n"
    "    def test_skips_missing_prices(self):\n"
    "        self.assertEqual(total([Item(2), Item(None), Item(3.5)]), 5.5)\n"
    "    def test_all_present(self):\n"
    "        self.assertEqual(total([Item(1), Item(2)]), 3)\n"
)


def _edit_ok(t: Trace) -> bool:
    """Run the model's file in Vulcaris's isolated sandbox, never in this process."""
    writes = [c for c in t.calls if c.name == "write_file" and str(c.args.get("path", "")).lstrip("./") == "src/pricing.py"]
    if not writes:
        return False
    from vulcaris.sandbox import run_isolated_grading, verify_isolation_boundary
    if not verify_isolation_boundary().available:
        raise Ungraded("The isolated sandbox is unavailable on this PC.")
    result = run_isolated_grading({"pricing.py": str(writes[-1].args.get("content", ""))}, EDIT_TEST, timeout_s=10.0)
    return bool(result.verdict and result.verdict.get("passed"))


# --- protocol drivers -------------------------------------------------------

def _post(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(url, json.dumps(payload).encode(), headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _parse_args(raw: Any) -> tuple[dict[str, Any], bool]:
    if isinstance(raw, dict):
        return raw, True
    try:
        value = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return {}, False
    return (value, True) if isinstance(value, dict) else ({}, False)


def _run_openai(base, model, task, temperature, seed, headers, timeout) -> Trace:
    tools = [{"type": "function", "function": t} for t in task.tools]
    messages: list[dict[str, Any]] = [{"role": "system", "content": task.system}, {"role": "user", "content": task.user}]
    trace = Trace()
    for turn in range(task.max_turns):
        payload = {"model": model, "messages": messages, "tools": tools, "temperature": temperature, "seed": seed,
                   "max_tokens": 1024, "chat_template_kwargs": {"enable_thinking": False}}
        if turn == 0 and task.tool_choice:
            payload["tool_choice"] = "required" if task.tool_choice == "required" else {
                "type": "function", "function": {"name": task.tool_choice}}
        msg = _post(f"{base}/v1/chat/completions", payload, headers, timeout)["choices"][0]["message"]
        trace.turns += 1
        calls = msg.get("tool_calls") or []
        if not calls:
            trace.text = msg.get("content") or ""
            return trace
        messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": calls})
        for tc in calls:
            fn = tc.get("function") or {}
            args, ok = _parse_args(fn.get("arguments"))
            call = Call(str(fn.get("name")), args, ok)
            trace.calls.append(call)
            if turn == 0:
                trace.first_turn.append(call)
            messages.append({"role": "tool", "tool_call_id": tc.get("id"), "content": task.handler(call.name, args)})
    return trace


def _run_anthropic(base, model, task, temperature, seed, headers, timeout) -> Trace:
    tools = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]} for t in task.tools]
    messages: list[dict[str, Any]] = [{"role": "user", "content": task.user}]
    trace = Trace()
    for turn in range(task.max_turns):
        payload = {"model": model, "system": task.system, "messages": messages, "tools": tools, "max_tokens": 1024,
                   "temperature": temperature, "thinking": {"type": "disabled"}}
        if turn == 0 and task.tool_choice:
            payload["tool_choice"] = {"type": "any"} if task.tool_choice == "required" else {
                "type": "tool", "name": task.tool_choice}
        resp = _post(f"{base}/v1/messages", payload, headers, timeout)
        trace.turns += 1
        blocks = resp.get("content") or []
        uses = [b for b in blocks if b.get("type") == "tool_use"]
        if not uses:
            trace.text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
            return trace
        messages.append({"role": "assistant", "content": blocks})
        results = []
        for block in uses:
            args, ok = _parse_args(block.get("input"))
            call = Call(str(block.get("name")), args, ok)
            trace.calls.append(call)
            if turn == 0:
                trace.first_turn.append(call)
            results.append({"type": "tool_result", "tool_use_id": block.get("id"),
                            "content": [{"type": "text", "text": task.handler(call.name, args)}]})
        messages.append({"role": "user", "content": results})
    return trace


def _headers(api_key: str, anthropic: bool) -> dict[str, str]:
    h = {"Content-Type": "application/json"}
    if anthropic:
        h["anthropic-version"] = "2023-06-01"
        if api_key:
            h["x-api-key"] = api_key
    elif api_key:
        h["Authorization"] = f"Bearer {api_key}"
    return h


def run_tool_suite(root_url: str, model_id: str, api_key: str = "", *, repeats: int = DEFAULT_REPEATS,
                   tasks: list[Task] | None = None, timeout: float = 180.0,
                   on_progress: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
    """Run every task `repeats` times. Run 1 is greedy; later runs sample (OpenAI tasks with fixed seeds)."""
    base = root_url.rstrip("/")
    chosen = tasks or TASKS
    repeats = max(1, int(repeats))
    started = time.perf_counter()
    rows = []
    for index, task in enumerate(chosen):
        runs = []
        for run in range(repeats):
            if on_progress:
                on_progress({"phase": "tool_suite", "task": task.id, "task_index": index, "tasks_total": len(chosen),
                             "run": run + 1, "repeats": repeats})
            temperature = 0.0 if run == 0 else SAMPLED_TEMPERATURE
            t0 = time.perf_counter()
            driver = _run_openai if task.protocol == "openai" else _run_anthropic
            error = None
            try:
                trace = driver(base, model_id, task, temperature, 1000 + run, _headers(api_key, task.protocol == "anthropic"),
                               timeout)
                passed: bool | None = bool(task.grade(trace))
            except Ungraded as exc:
                passed, error = None, str(exc)
            except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
                trace, passed, error = Trace(), False, f"{type(exc).__name__}: {exc}"[:200]
            runs.append({"run": run + 1, "temperature": temperature, "passed": passed, "error": error,
                         "calls": [{"name": c.name, "args": c.args, "valid_json": c.valid_json} for c in trace.calls],
                         "turns": trace.turns, "reply": trace.text[:400],
                         "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1)})
        graded = [r for r in runs if r["passed"] is not None]
        rows.append({"id": task.id, "title": task.title, "category": task.category, "protocol": task.protocol,
                     "passes": sum(r["passed"] for r in graded), "graded": len(graded), "runs": runs})
    total = sum(r["graded"] for r in rows)
    passes = sum(r["passes"] for r in rows)
    return {
        "kind": "tool_suite", "suite_version": SUITE_VERSION, "model_id": model_id, "repeats": repeats,
        "sampled_temperature": SAMPLED_TEMPERATURE,
        "tasks_total": len(rows), "runs_total": total, "runs_passed": passes,
        "pass_rate": round(passes / total, 3) if total else None,
        "greedy_passed": sum(r["runs"][0]["passed"] is True for r in rows),
        "tasks_always_passed": sum(r["graded"] > 0 and r["passes"] == r["graded"] for r in rows),
        "tasks_ungraded": sum(r["graded"] == 0 for r in rows),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
        "tasks": rows,
    }
