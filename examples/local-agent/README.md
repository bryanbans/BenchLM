# Your own AI agent, without a subscription

OpenCode edits two real Python files in a disposable folder. Vulcaris serves the local model. The Python launcher prepares the folder, starts the OpenCode CLI and checks the resulting source code. It never sends model requests or applies the patch itself.

## Run OpenCode

1. Use a local checkout or extract the [source ZIP](https://github.com/bryanbans/Vulcaris/archive/refs/heads/main.zip). You need Python 3.10+ and OpenCode. We tested the native Windows executable from OpenCode 1.19.6. Check your version with `opencode --version`.
2. In Vulcaris start **Qwen 2.5 Coder 7B** with **16,384 tokens** of context. Enable **Offline Lock**. In **Connect to Vulcaris**, confirm the local port. The supplied configuration assumes a loopback API without authentication. If yours requires a key, keep it enabled and use your own configured client.
3. From the repository root, run the following command. The launcher uses a fresh temporary profile and project for each run.

```powershell
python examples/local-agent/run_opencode.py
```

If your local port differs from 4141, add `--port` followed by the port number. If your Windows installation uses a shell wrapper, supply `--opencode "C:\path\to\opencode.exe"` with the native executable’s path.

### What runs

The launcher copies the sample strings from [audit.py](audit.py) into three files and attaches them to OpenCode. It uses [this prompt](prompt.txt) and a copy of [this configuration](opencode-demo.json). The effective command inside the new folder is shown below with the prompt abbreviated.

```text
opencode run --format json -m vulcaris/qwen2.5-coder-7b -f export.py -f invite.py -f events.py -- "<prompt>"
```

The prompt specifies the helper and the argument order. OpenCode has to generate and write both files. The configuration uses the local provider for main and small-model requests, permits reads of the sample files and limits edits by filename suffix to the two callers. Shell tools are denied. Those permissions are for this disposable sample only. OpenCode is a separate application with its own storage and network access. Offline Lock controls Vulcaris. Use only the supplied examples here.

### Verify the route and the patch

- In **Power → Monitor & Logs**, expand the **External client** requests. Look for `/v1/chat/completions`, the 7B model and tool calls. Additional requests may handle titles or the final reply.
- Look for completed writes to `export.py` and `invite.py`. Open the scratch path printed at startup to review the edits. The parent folder retains the temporary profile and raw OpenCode events in `events.jsonl`. Keep raw logs private.
- The checker compares both Python syntax trees to expected edits without executing the generated files. It checks that `events.py` and the project file list stayed unchanged. A failed write, extra code, or reversed arguments fails the run. A different but valid implementation may also fail this narrow test.

### What happened on one PC

Vulcaris 0.42.1, Windows 11, RTX 5070 Ti 16 GiB, Qwen 2.5 Coder 7B Q4_K_M already loaded. Timings include OpenCode startup. Each run used a new folder. The first used a longer temporary path and overlapped other runs. These observations illustrate variability, not a controlled speed comparison.

| Run | OpenCode elapsed | Both writes completed | File checks |
| --- | ---: | --- | --- |
| 1 | 61.1 s | Yes | Passed |
| 2 | 3.8 s | Yes | Passed |
| 3 | 3.7 s | Yes | Passed |
| 4 | 3.7 s | Yes | Failed, both signatures reversed |

[Review the four outputs, write events and a matching Vulcaris request](opencode-results.json). Local paths and session IDs are omitted. The four runs use the final prompt after tuning. Earlier attempts included a 30B run that repeated invalid edits and a 7B run that described changes without making them. This exercise uses a small, guided refactor and does not rank the models.

## Compare with the API-only check

Two handlers write customer addresses to application logs. The existing audit helper records an internal ID instead. Can your local model route both handlers through it without changing what the callers return?

### Run the API check

1. Start a tool-capable model in Vulcaris. The recorded run used Qwen3 30B-A3B Q4_K_M. Wait for it to load. Enable Offline Lock.
2. In **Connect to Vulcaris**, check the local port. This example uses the default loopback API with no API key. If your setup requires authentication, keep it enabled and use your configured client instead.
3. Save [audit.py](audit.py) locally and run it from that folder with Python 3.10 or newer. It uses only the standard library.

```powershell
python audit.py
```

If your model or port differs, supply the actual values, for example `python audit.py --model qwen2.5-coder-7b --port 4141`. Use **Power → Monitor & Logs** to confirm which model handled the requests.

The client sends two requests directly to 127.0.0.1. The first asks for a tool call to read three in-memory sample files. The second returns those sources to the model and asks it to propose both replacement files. The client compares their parsed Python syntax trees to the expected edits. It never reads your repository, writes the patch or executes generated code. An equivalent rewrite can fail this narrow check.

### API-only result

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
