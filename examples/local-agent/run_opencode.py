"""Run OpenCode against a disposable project and check its on-disk edits."""
import argparse
import difflib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from audit import HELPER, SOURCES, matches


HERE = Path(__file__).resolve().parent


def demo_environment(root):
    keep = {"SYSTEMROOT", "WINDIR", "PATH", "COMSPEC", "PATHEXT", "TEMP", "TMP",
            "OS", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "SYSTEMDRIVE", "LANG"}
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME",
                "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"):
        (root / key).mkdir()
        env[key] = str(root / key)
    for option in ("PROJECT_CONFIG", "DEFAULT_PLUGINS", "EXTERNAL_SKILLS", "CLAUDE_CODE",
                   "MODELS_FETCH", "AUTOUPDATE", "LSP_DOWNLOAD", "AUTO_COMPACT"):
        env["OPENCODE_DISABLE_" + option] = "1"
    env["OPENCODE_CONFIG"] = str(root / "config.json")
    return env


def verify(project):
    passed = 0
    for name, before in SOURCES.items():
        path = project / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            print("FAIL", name)
            continue
        after = path.read_text(encoding="utf-8", errors="replace")
        for line in difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="", n=0):
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                print("  " + line)
        ok = matches(name, after)
        print("PASS" if ok else "FAIL", name)
        passed += ok
    helper = project / "events.py"
    unchanged = (not helper.is_symlink() and helper.is_file()
                 and helper.read_bytes() == HELPER.encode())
    clean = {p.name for p in project.iterdir()} == {*SOURCES, "events.py"}
    print("PASS" if unchanged and clean else "FAIL", "helper and project file list unchanged")
    return passed == 2 and unchanged and clean


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4141)
    parser.add_argument("--opencode", default="opencode", help="Path to the OpenCode executable")
    args = parser.parse_args()
    exe = shutil.which(args.opencode)
    if not exe or not 1 <= args.port <= 65535:
        parser.error("Install OpenCode or specify its executable, and use a valid local port.")
    if os.name == "nt" and Path(exe).suffix.lower() != ".exe":
        parser.error("Pass the full path to opencode.exe with --opencode instead of a shell wrapper.")
    root = Path(tempfile.mkdtemp(prefix="vulcaris-agent-"))
    project = root / "refactor"
    project.mkdir()
    print("Scratch project:", project, flush=True)
    for name, source in {**SOURCES, "events.py": HELPER}.items():
        (project / name).write_bytes(source.encode())
    config = json.loads((HERE / "opencode-demo.json").read_text())
    config["provider"]["vulcaris"]["options"]["baseURL"] = f"http://127.0.0.1:{args.port}/v1"
    (root / "config.json").write_text(json.dumps(config), encoding="utf-8")
    prompt = (HERE / "prompt.txt").read_text().strip()
    command = [str(Path(exe).resolve()), "run", "--format", "json", "-m", config["model"],
               "-f", "export.py", "-f", "invite.py", "-f", "events.py", "--", prompt]
    print("OpenCode  / ", config["model"], " /  127.0.0.1:" + str(args.port), flush=True)
    env = demo_environment(root)
    start = time.monotonic()
    try:
        run = subprocess.run(command, cwd=project, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=120)
    except subprocess.TimeoutExpired:
        raise SystemExit("OpenCode timed out. Check the model and local endpoint.") from None
    elapsed = time.monotonic() - start
    (root / "events.jsonl").write_bytes(run.stdout)
    writes = set()
    error = run.returncode != 0
    for line in run.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "error":
            error = True
        if event.get("type") != "tool_use":
            continue
        part = event["part"]
        state = part["state"]
        name = Path(state["input"].get("filePath", "")).name
        print(part["tool"], name, state["status"])
        if state["status"] != "completed":
            error = True
        elif part["tool"] in ("edit", "write"):
            writes.add(name)
    ok = verify(project) and writes == set(SOURCES) and not error
    print(f"OpenCode elapsed: {elapsed:.1f} s")
    if not ok:
        print("Check the files and events.jsonl in the scratch folder.")
    return int(not ok)


if __name__ == "__main__":
    raise SystemExit(main())
