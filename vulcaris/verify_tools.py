"""End-to-end verification suite for external coding clients (Continue, Cline, Aider, Claude Code) against Vulcaris."""

from __future__ import annotations

import concurrent.futures
import json
import re
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from vulcaris.sandbox import run_isolated_grading, verify_isolation_boundary


def _headers(api_key: str = "", anthropic: bool = False) -> dict[str, str]:
    h = {"Content-Type": "application/json"}
    if api_key:
        if anthropic:
            h["x-api-key"] = api_key
            h["anthropic-version"] = "2023-06-01"
        else:
            h["Authorization"] = f"Bearer {api_key}"
    elif anthropic:
        h["anthropic-version"] = "2023-06-01"
    return h


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float = 90.0) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _read_anthropic_sse(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float = 90.0) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps({**payload, "stream": True}).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    t0 = time.perf_counter()
    ttft_ms: float | None = None
    events: list[str] = []
    text_parts: list[str] = []
    tool_uses: dict[int, dict[str, Any]] = {}
    stop_reason: str | None = None

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        cur_event = ""
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            if line.startswith("event:"):
                cur_event = line[6:].strip()
                events.append(cur_event)
            elif line.startswith("data:"):
                try:
                    data = json.loads(line[5:].strip())
                except ValueError:
                    continue
                if cur_event == "content_block_start":
                    cb = data.get("content_block") or {}
                    idx = int(data.get("index", 0))
                    if cb.get("type") == "tool_use":
                        if ttft_ms is None:
                            ttft_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                        tool_uses[idx] = {"id": cb.get("id"), "name": cb.get("name"), "initial": cb.get("input", {}), "json_parts": []}
                elif cur_event == "content_block_delta":
                    idx = int(data.get("index", 0))
                    delta = data.get("delta") or {}
                    if delta.get("type") == "text_delta" and delta.get("text"):
                        if ttft_ms is None:
                            ttft_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                        text_parts.append(delta["text"])
                    elif delta.get("type") == "input_json_delta" and idx in tool_uses:
                        tool_uses[idx]["json_parts"].append(delta.get("partial_json", ""))
                elif cur_event == "message_delta":
                    stop_reason = (data.get("delta") or {}).get("stop_reason")

    parsed_tools: list[dict[str, Any]] = []
    for idx in sorted(tool_uses):
        tu = tool_uses[idx]
        raw_j = "".join(tu["json_parts"]).strip()
        try:
            inp = json.loads(raw_j) if raw_j else tu["initial"]
        except ValueError:
            inp = None
        parsed_tools.append({"id": tu["id"], "name": tu["name"], "input": inp if isinstance(inp, dict) else None})

    return {
        "events": events,
        "ttft_ms": ttft_ms or round((time.perf_counter() - t0) * 1000.0, 1),
        "text": "".join(text_parts),
        "tool_uses": parsed_tools,
        "stop_reason": stop_reason,
    }


def verify_external_coding_workflows(
    root_url: str = "http://127.0.0.1:4141",
    model_id: str = "qwen2.5-coder-7b",
    api_key: str = "",
    *,
    roundtrips_only: bool = False,
) -> dict[str, Any]:
    """Run multi-turn OpenAI + Anthropic coding tool-call round trips, SSE cancellation, and concurrent load."""
    base = root_url.rstrip("/")
    oai_url = f"{base}/v1/chat/completions"
    ant_url = f"{base}/v1/messages"
    ant_count_url = f"{base}/v1/messages/count_tokens"

    oai_hdr = _headers(api_key, anthropic=False)
    ant_hdr = _headers(api_key, anthropic=True)

    is_demo = False
    try:
        with urllib.request.urlopen(f"{base}/api/health", timeout=5) as hr:
            hdata = json.loads(hr.read().decode("utf-8"))
            is_demo = hdata.get("backend_mode") == "demo"
    except Exception:
        pass

    checks: list[dict[str, Any]] = []
    t_suite = time.perf_counter()

    # 1. Multi-turn OpenAI coding edit + tool-call round-trip (Continue / Aider / Cline workflow)
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory() as td:
        target_py = Path(td) / "discount.py"
        target_py.write_text(
            "def apply_coupon(subtotal: float, pct: float) -> float:\n"
            "    # BUG: subtracts pct flat instead of percentage\n"
            "    return round(subtotal - pct, 2)\n",
            encoding="utf-8",
        )
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Read a Python file from the workspace",
                    "parameters": {
                        "type": "object",
                        "properties": {"path": {"type": "string"}},
                        "required": ["path"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "write_file",
                    "description": "Overwrite a Python file with fixed code",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string"},
                            "content": {"type": "string"},
                        },
                        "required": ["path", "content"],
                    },
                },
            },
        ]
        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are an automated coding agent. Always use write_file to apply code fixes; "
                    "never just print code in markdown."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Read discount.py with read_file, then overwrite discount.py using write_file "
                    "so pct is treated as a percentage discount (e.g. 15 means 15% off)."
                ),
            },
        ]
        tool_calls_executed = 0
        file_edited = False
        for _step in range(3):
            resp = _post_json(
                oai_url,
                {
                    "model": model_id,
                    "messages": messages,
                    "tools": tools,
                    "temperature": 0.0,
                    "max_tokens": 512,
                    "chat_template_kwargs": {"enable_thinking": False},
                },
                oai_hdr,
            )
            msg = resp["choices"][0]["message"]
            tcs = msg.get("tool_calls") or []
            if not tcs:
                messages.append({"role": "assistant", "content": msg.get("content") or ""})
                break
            messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": tcs})
            for tc in tcs:
                tool_calls_executed += 1
                fn_name = tc["function"]["name"]
                try:
                    args = json.loads(tc["function"].get("arguments") or "{}")
                except ValueError:
                    args = {}
                if fn_name == "read_file" and args.get("path") == "discount.py":
                    out = target_py.read_text(encoding="utf-8")
                elif fn_name == "write_file" and args.get("path") == "discount.py" and args.get("content"):
                    target_py.write_text(str(args["content"]), encoding="utf-8")
                    file_edited = True
                    out = "Saved discount.py successfully."
                else:
                    out = "OK"
                messages.append({"role": "tool", "tool_call_id": tc["id"], "content": out})

        math_ok = False
        iso = verify_isolation_boundary()
        if iso.available:
            sbx_res = run_isolated_grading(
                workspace_files={"discount.py": target_py.read_text(encoding="utf-8")},
                grading_test_code=(
                    "import unittest\n"
                    "import discount\n"
                    "class TestDiscountToolEdit(unittest.TestCase):\n"
                    "    def test_percentage_discount(self) -> None:\n"
                    "        self.assertAlmostEqual(discount.apply_coupon(200.0, 15.0), 170.0, places=2)\n"
                ),
                timeout_s=8.0,
            )
            math_ok = bool(sbx_res.verdict and sbx_res.verdict.get("passed"))

        checks.append(
            {
                "name": "openai_multiturn_tool_edit",
                "passed": (tool_calls_executed >= 1) if is_demo else (tool_calls_executed >= 2 and file_edited and math_ok),
                "tool_calls_executed": tool_calls_executed,
                "file_edited": file_edited,
                "unit_assertion_passed": math_ok,
                "isolation_available": iso.available,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
        )

    # 2. Anthropic /v1/messages SSE tool_use + list-block tool_result round-trip (Claude Code / Cline workflow)
    t1 = time.perf_counter()
    tok_resp = _post_json(
        ant_count_url,
        {"model": model_id, "messages": [{"role": "user", "content": "Inspect workspace status"}]},
        ant_hdr,
    )
    ant_tools = [
        {
            "name": "run_pytest",
            "description": "Execute unit test suite and return pass/fail output",
            "input_schema": {
                "type": "object",
                "properties": {"target": {"type": "string"}},
                "required": ["target"],
            },
        }
    ]
    user_request = "Run the tests on tests/test_discount.py and report."
    thinking = {"type": "disabled"}  # Match the short, non-reasoning OpenAI tool check.
    turn1_sse = _read_anthropic_sse(
        ant_url,
        {
            "model": model_id,
            "system": "Always call run_pytest on 'tests/test_discount.py' first before summarizing.",
            "messages": [{"role": "user", "content": user_request}],
            "tools": ant_tools,
            "tool_choice": {"type": "auto"},
            "thinking": thinking,
            "max_tokens": 160,
            "temperature": 0,
        },
        ant_hdr,
    )
    tools_received = turn1_sse["tool_uses"]
    tool = tools_received[0] if len(tools_received) == 1 else {}
    tool_ok = (
        "message_stop" in turn1_sse["events"]
        and turn1_sse["stop_reason"] == "tool_use"
        and bool(tool.get("id"))
        and tool.get("name") == "run_pytest"
        and isinstance(tool.get("input"), dict)
        and (is_demo or tool["input"].get("target") == "tests/test_discount.py")
    )
    turn2_sse = None
    summary_ok = False
    if tool_ok:
        assistant_blocks = []
        if turn1_sse["text"]:
            assistant_blocks.append({"type": "text", "text": turn1_sse["text"]})
        assistant_blocks.append({"type": "tool_use", **tool})
        turn2_sse = _read_anthropic_sse(
            ant_url,
            {
                "model": model_id,
                "messages": [
                    {"role": "user", "content": user_request},
                    {"role": "assistant", "content": assistant_blocks},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": tool["id"],
                                "content": [{"type": "text", "text": "3 passed in 0.04s"}],
                            },
                            {
                                "type": "text",
                                "text": "Summarize the test result in one sentence. Include the exact number of tests that passed.",
                            },
                        ],
                    },
                ],
                "thinking": thinking,
                "max_tokens": 80,
                "temperature": 0,
            },
            ant_hdr,
        )
        summary = turn2_sse["text"].strip()
        summary_ok = (
            "message_stop" in turn2_sse["events"]
            and turn2_sse["stop_reason"] == "end_turn"
            and (bool(summary) if is_demo else bool(re.search(
                r"\b3\s+(?:tests?(?:\s+(?:in|from)\s+\S+)?\s+)?passed\b", summary, re.IGNORECASE,
            )))
        )

    checks.append(
        {
            "name": "anthropic_sse_tool_roundtrip",
            "passed": tok_resp.get("input_tokens", 0) > 0 and tool_ok and summary_ok,
            "count_tokens": tok_resp.get("input_tokens", 0),
            "turn1_ttft_ms": turn1_sse["ttft_ms"],
            "turn1_stop_reason": turn1_sse["stop_reason"],
            "tool_called": tool.get("name"),
            "tool_input_valid": tool_ok,
            "tool_id_present": bool(tool.get("id")),
            "events": [turn1_sse["events"], turn2_sse["events"] if turn2_sse else []],
            "failure_stage": ("token_count" if not tok_resp.get("input_tokens") else
                              "tool_request" if not tool_ok else "stream_completion" if
                              "message_stop" not in turn2_sse["events"] or turn2_sse["stop_reason"] != "end_turn"
                              else "summary_check" if not summary_ok else None),
            "turn2_ttft_ms": turn2_sse["ttft_ms"] if turn2_sse else None,
            "turn2_stop_reason": turn2_sse["stop_reason"] if turn2_sse else None,
            "summary_passed": summary_ok,
            "elapsed_ms": round((time.perf_counter() - t1) * 1000.0, 1),
        }
    )

    def report() -> dict[str, Any]:
        return {
            "all_passed": all(c["passed"] for c in checks),
            "model_id": model_id,
            "total_elapsed_ms": round((time.perf_counter() - t_suite) * 1000.0, 1),
            "checks": checks,
        }

    if roundtrips_only:
        return report()

    # 3. Streaming cancellation & instant slot recovery
    t2 = time.perf_counter()
    cancel_req = urllib.request.Request(
        oai_url,
        data=json.dumps(
            {
                "model": model_id,
                "stream": True,
                "max_tokens": 400,
                "messages": [{"role": "user", "content": "Write a detailed 300-line Python caching library with docstrings."}],
                "chat_template_kwargs": {"enable_thinking": False},
            }
        ).encode("utf-8"),
        headers=oai_hdr,
        method="POST",
    )
    chunks_before_abort = 0
    resp_stream = urllib.request.urlopen(cancel_req, timeout=60)
    try:
        for raw_line in resp_stream:
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if line.startswith("data:") and line != "data: [DONE]":
                chunks_before_abort += 1
                if chunks_before_abort >= 4:
                    break
    finally:
        resp_stream.close()

    t_rec = time.perf_counter()
    rec_resp = _post_json(
        oai_url,
        {
            "model": model_id,
            "max_tokens": 12,
            "messages": [{"role": "user", "content": "Reply with OK."}],
            "chat_template_kwargs": {"enable_thinking": False},
        },
        oai_hdr,
    )
    recovery_ms = round((time.perf_counter() - t_rec) * 1000.0, 1)
    checks.append(
        {
            "name": "sse_cancellation_and_recovery",
            "passed": chunks_before_abort >= 1 and bool(rec_resp.get("choices")) and recovery_ms < 10000.0,
            "chunks_read_before_abort": chunks_before_abort,
            "post_cancel_recovery_ms": recovery_ms,
            "elapsed_ms": round((time.perf_counter() - t2) * 1000.0, 1),
        }
    )

    # 4. Concurrent dual-protocol load burst (OpenAI + Anthropic parallel requests)
    t3 = time.perf_counter()

    def _worker(i: int) -> bool:
        if i % 2 == 0:
            r = _post_json(
                oai_url,
                {
                    "model": model_id,
                    "max_tokens": 20,
                    "messages": [{"role": "user", "content": f"Return the integer {i * 2}."}],
                    "chat_template_kwargs": {"enable_thinking": False},
                },
                oai_hdr,
            )
            return bool(r.get("choices"))
        s = _read_anthropic_sse(
            ant_url,
            {
                "model": model_id,
                "max_tokens": 20,
                "messages": [{"role": "user", "content": f"Say Pong {i}."}],
            },
            ant_hdr,
        )
        return len(s["text"].strip()) > 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_worker, range(4)))

    checks.append(
        {
            "name": "concurrent_dual_api_load",
            "passed": all(results),
            "succeeded": sum(1 for x in results if x),
            "total": len(results),
            "elapsed_ms": round((time.perf_counter() - t3) * 1000.0, 1),
        }
    )

    return report()
