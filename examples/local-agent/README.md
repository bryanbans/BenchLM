# Stop logging customer email addresses

Two handlers write customer addresses to application logs. The existing audit helper records an internal ID instead. Can your local model route both handlers through it without changing what the callers return?

## Run the check

1. Start a tool-capable model in Vulcaris. The recorded run used Qwen3 30B-A3B Q4_K_M. Wait for it to load. Enable Offline Lock.
2. In **Connect to Vulcaris**, check the local port. This example uses the default loopback API with no API key. If your setup requires authentication, keep it enabled and use your configured client instead.
3. Save [audit.py](audit.py) locally and run it from that folder with Python 3.10 or newer. It uses only the standard library.

```powershell
python audit.py
```

If your model or port differs, supply the actual values, for example `python audit.py --model qwen2.5-coder-7b --port 4141`. Use **Power → Monitor & Logs** to confirm which model handled the requests.

The client sends two requests directly to 127.0.0.1. The first asks for a tool call to read three in-memory sample files. The second returns those sources to the model and asks it to propose both replacement files. The client compares their parsed Python syntax trees to the expected edits. It never reads your repository, writes the patch or executes generated code. An equivalent rewrite can fail this narrow check.

## Recorded result

On Windows with Vulcaris 0.42.1, Offline Lock and a 16 GiB RTX 5070 Ti, one warm run returned the following output. The model was already loaded. Runtime and responses vary.

```text
Received read_sources
Received propose_patch
export.py PASS
invite.py PASS
2/2 files matched in 17.1 s. No files changed.
```

The [published coding suite](../../docs/benchmarks/8-12-gib.md) measures separate tasks and tool checks. This script is a minimal API client. To try an external agent, follow [Connect coding tools](../../docs/GUIDE.md#connect-coding-tools). Use a scratch directory, check provider settings and review the client’s permissions and network activity before sharing sensitive code.

## Try an editor

Create these three files in an empty folder. They are excerpts for a patch review. The application functions they call are intentionally omitted. Open only this folder in your agent and use the [refactor prompt](../../README.md#coding-tools). Review both diffs and confirm that only the import and logging lines changed.

**export.py**

```python
def export(user, log):
    log.info("export %s", user.email)
    return build_export(user)
```

**invite.py**

```python
def invite(user, log):
    log.info("invite %s", user.email)
    return send_invite(user)
```

**events.py**

```python
def audit(log, action, user):
    log.info("%s %s", action, user.id)
```
