"""Recover tool calls that a model wrote as text instead of in the engine's tool-call format.

Some models, such as Qwen 2.5 Coder 7B on llama.cpp, often answer a tool request with a fenced JSON
object or a `<function …>` tag. The engine then returns it as plain text and the client cannot run it.
Vulcaris converts it only when the call names a tool the request declared and its arguments are a
complete JSON object.
"""

from __future__ import annotations

import html
import json
import re
import time
from typing import Any

_TAGS = ("<tool_call>", "<function", "<response>", "<tools>")
_FUNCTION_ATTR = re.compile(
    r"<function\s+name\s*=\s*([\"'])([\w.\-]+)\1\s+(?:arguments|parameters)\s*=\s*([\"'])(.*?)\3\s*/?>", re.S)
_FUNCTION_EQ = re.compile(r"<function=([\w.\-]+)>\s*(.*?)\s*</function>", re.S)
# Text allowed between consecutive calls: whitespace, wrappers and JSON list punctuation.
_BETWEEN = re.compile(r"(?:\s|```(?:json)?|</?tool_call>|</?response>|</?tools>|[{}\[\],])*")


def declared_names(tools: list[dict[str, Any]] | None) -> set[str]:
    names = set()
    for tool in tools or []:
        if isinstance(tool, dict):
            name = (tool.get("function") or {}).get("name") or tool.get("name")
            if isinstance(name, str) and name:
                names.add(name)
    return names


def requires_tool(tool_choice: Any) -> bool:
    """True when the client demanded a tool call (OpenAI or Anthropic form)."""
    if tool_choice == "required":
        return True
    return isinstance(tool_choice, dict) and tool_choice.get("type") in ("function", "tool", "any")


def _arguments(value: Any) -> dict[str, Any] | None:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return None
    return value if isinstance(value, dict) else None


def _call(name: str, args: dict[str, Any], index: int, stamp: int) -> dict[str, Any]:
    return {"id": f"call_{stamp}_{index}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


def extract_calls(content: Any, tools: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Tool calls written as text: the first run of consecutive calls, in order.

    Only declared tools with complete JSON object arguments count. Text after the first run, such as a
    model rambling on and inventing more calls, is ignored.
    """
    names = declared_names(tools)
    if not names or not isinstance(content, str) or ("{" not in content and "<function" not in content):
        return []
    found: list[tuple[int, int, str, dict[str, Any]]] = []
    covered: list[tuple[int, int]] = []
    for match in _FUNCTION_ATTR.finditer(content):
        args = _arguments(html.unescape(match.group(4)))
        if match.group(2) in names and args is not None:
            found.append((match.start(), match.end(), match.group(2), args))
        covered.append(match.span())
    for match in _FUNCTION_EQ.finditer(content):
        args = _arguments(match.group(2))
        if match.group(1) in names and args is not None:
            found.append((match.start(), match.end(), match.group(1), args))
        covered.append(match.span())
    decoder = json.JSONDecoder()
    pos = 0
    while (brace := content.find("{", pos)) != -1:
        if any(start <= brace < end for start, end in covered):
            pos = brace + 1
            continue
        try:
            obj, end = decoder.raw_decode(content, brace)
        except ValueError:
            pos = brace + 1
            continue
        pos = end
        if not isinstance(obj, dict) or obj.get("name") not in names:
            continue
        raw = obj["arguments"] if "arguments" in obj else obj["input"] if "input" in obj else obj.get("parameters", {})
        args = _arguments(raw)
        # A tool definition echoed back has a JSON schema here, not arguments.
        if args is not None and not ("parameters" in obj and "arguments" not in obj and args.get("type") == "object"
                                     and "properties" in args):
            found.append((brace, end, obj["name"], args))
    run: list[tuple[str, dict[str, Any]]] = []
    previous_end = None
    for start, end, name, args in sorted(found, key=lambda f: f[0]):
        if previous_end is not None and not _BETWEEN.fullmatch(content[previous_end:start]):
            break
        run.append((name, args))
        previous_end = end
    stamp = int(time.time())
    return [_call(name, args, i, stamp) for i, (name, args) in enumerate(run)]


def starts_like_call(text: str) -> str:
    """Classify the start of a streamed reply: "call", "text" or "wait" for more."""
    s = text.lstrip()
    if not s:
        return "wait"
    if s.startswith("{") or s.startswith(_TAGS):
        return "call"
    if any(tag.startswith(s) for tag in _TAGS):
        return "wait"
    if s.startswith("```"):
        first, newline, rest = s.partition("\n")
        if first[3:].strip().lower() not in ("", "json"):
            return "text"
        if not newline:
            return "wait"
        rest = rest.lstrip()
        if not rest:
            return "wait"
        return "call" if rest.startswith(("{", "<tool_call>", "<function")) else "text"
    if "```".startswith(s):
        return "wait"
    return "text"


def recover(content: Any, tools: list[dict[str, Any]] | None, *, finish_reason: str | None,
            tool_choice: Any = None, streamed: bool = False) -> list[dict[str, Any]]:
    """Calls to return in place of the text, or [] to leave the reply unchanged.

    A reply cut off at the token limit is converted only when the client required a tool call,
    because otherwise the text may be an unfinished answer. Streamed replies are held back only
    when they start like a call, so they are converted only then.
    """
    if finish_reason == "length" and not requires_tool(tool_choice):
        return []
    if streamed and starts_like_call(content or "") != "call":
        return []
    return extract_calls(content, tools)
