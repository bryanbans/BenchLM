"""Exercise two local tool calls. Never open a repository or run generated code."""
import argparse
import ast
import http.client
import json
import time


SOURCES = {
    "export.py": 'def export(user, log):\n    log.info("export %s", user.email)\n    return build_export(user)\n',
    "invite.py": 'def invite(user, log):\n    log.info("invite %s", user.email)\n    return send_invite(user)\n',
}
HELPER = 'def audit(log, action, user):\n    log.info("%s %s", action, user.id)\n'
TASK = """Refactor export.py and invite.py to keep email addresses out of logs.
First call read_sources. Then call propose_patch with both complete files.
In each file add 'from events import audit' at the top and replace only the
log.info statement with audit(log, action, user), where action is the original
lowercase verb as a string. Keep signatures and return statements unchanged."""


def tool(name, description, fields):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "required": fields,
                       "properties": {key: {"type": "string"} for key in fields}},
    }}


def call(port, model, messages, spec):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    try:
        body = json.dumps(dict(model=model, messages=messages, tools=[spec],
                               temperature=0, stream=False, max_tokens=2048))
        conn.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise SystemExit(f"Local API returned HTTP {response.status}. Check the running model, port and authentication.")
        message = json.load(response)["choices"][0]["message"]
    finally:
        conn.close()
    calls = message.get("tool_calls") or []
    name = spec["function"]["name"]
    if len(calls) != 1 or calls[0]["function"]["name"] != name:
        raise SystemExit(f"Expected a single {name} tool call. No patch accepted.")
    args = json.loads(calls[0]["function"]["arguments"])
    if not isinstance(args, dict) or set(args) != set(spec["function"]["parameters"]["required"]):
        raise SystemExit(f"Unexpected arguments for {name}.")
    messages.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": calls})
    print(f"Received {name}")
    return calls[0]["id"], args


def matches(filename, proposed):
    action = filename.split(".")[0]
    expected = 'from events import audit\n' + SOURCES[filename].replace(
        f'log.info("{action} %s", user.email)', f'audit(log, "{action}", user)')
    try:
        return isinstance(proposed, str) and ast.dump(ast.parse(proposed)) == ast.dump(ast.parse(expected))
    except (SyntaxError, ValueError, RecursionError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4141)
    parser.add_argument("--model", default="qwen3-30b-a3b")
    args = parser.parse_args()
    start = time.monotonic()
    messages = [{"role": "user", "content": TASK}]
    first = tool("read_sources", "Read the two callers and their shared helper.", [])
    second = tool("propose_patch", "Submit both revised Python source files.", list(SOURCES))
    uid, _ = call(args.port, args.model, messages, first)
    messages.append({"role": "tool", "tool_call_id": uid,
                     "content": json.dumps({**SOURCES, "events.py": HELPER})})
    _, patch = call(args.port, args.model, messages, second)
    passed = 0
    for name in SOURCES:
        ok = matches(name, patch[name])
        print(name, "PASS" if ok else "FAIL")
        passed += ok
    print(f"{passed}/2 files matched in {time.monotonic()-start:.1f} s. No files changed.")
    return int(passed != 2)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, http.client.HTTPException, KeyError, ValueError, IndexError, TypeError) as exc:
        raise SystemExit(f"Check the local API and tool response ({type(exc).__name__}).") from None
