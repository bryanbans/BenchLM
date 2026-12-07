# BenchLM

**BenchLM is an open-source desktop workbench for running AI on your own computer.** Install BenchLM, choose a model that fits your hardware, and use it for private chat, writing, coding, image understanding, and file analysis. With the inference runtime and model downloaded, built-in workflows can run offline without per-token API charges. BenchLM runs inference locally and stores your work on your machine. Connected tools and extensions can have their own networking and storage behavior.

## Product direction

BenchLM aims to make local AI approachable on consumer hardware from NVIDIA, AMD, Intel, and Apple. A first-time user should be able to install the app, get a model recommendation for their task, see the expected download size and memory needs, and get a useful answer without learning runtime flags. The [compatibility manifest](benchlm/manifest.json) tracks backend support by verification status. Hardware coverage, model capabilities, and third-party client behavior vary.

| Workflow | What users should be able to do |
| --- | --- |
| Private chat and content creation | Ask questions, brainstorm, draft emails, and revise or generate text. |
| Files and images | Summarize meeting notes, extract action items, inspect images with a vision-capable model, and analyze PDFs with links back to source pages. |
| Coding | Explain code, debug changes, write scripts, and connect compatible tools to BenchLM's local OpenAI or Anthropic API. |
| Research and learning | Explore unfamiliar topics, organize notes, and turn supplied material into study guides. |
| Model exploration | Discover and run compatible local models, compare quality and speed, and understand memory limits before downloading larger weights. |

Model recommendations, memory planning, and benchmarks help people decide what to run on their hardware. Coding-client telemetry helps them confirm that their tool is using the intended local model. Put advanced controls and benchmark details where users can find them when needed, and keep the everyday chat and file workflows simple.

Prioritize the first useful offline session. A milestone should make it easier to install BenchLM, choose and run a suitable model, complete an everyday task, or connect and verify a local coding tool. Expand hardware and client coverage using reproducible checks, and label measured results and estimates clearly.

## Start with a local chat

Open the desktop app and follow the setup card in **Chat**. It guides you through installing the local engine, downloading a recommended model when one fits, and starting the model. Setup and downloads require internet access. Afterward, ask a question or attach a local file. Use a vision-capable model for images.

The top-bar workspace selector starts in **Basic** for chat, files, and models. Choose **Advanced** for runtime tuning, benchmarks, hardware monitoring, and coding tools. The selection is saved on this installation. Setup and reset are available in both modes.

**Models** is the place to switch models or try a sample chat. **Hardware & benchmarks** shows fit estimates and measured results. **Model settings** opens context, cache, GPU, and system-instruction controls. Open **Advanced** in the sidebar for engine logs and coding-tool connections. Live Preview runs self-contained HTML or SVG and blocks external resource requests.

## Try three real-world workflows

| Who | Start with | Leave with |
| --- | --- | --- |
| Small business owner | [A print queue with too little press time](examples/README.md#1-small-business-owner--catch-a-missed-pickup-before-it-happens) | A production sequence, a flagged deadline, and a customer reply to review. |
| Student | [Field notes and a quiz rubric](examples/README.md#2-student--practice-the-reasoning-the-quiz-will-test) | A one-question-at-a-time study session that challenges unsupported conclusions. |
| Personal organization | [A scattered inbox and a busy week](examples/README.md#3-personal-organization--make-a-week-plan-that-respects-closing-times) | A realistic schedule, a packing checklist, and a pending confirmation to send. |

Each demo includes fictional attachments, a prompt you can paste into BenchLM, and expected results you can check. [Open the full demo guide](examples/README.md).

## External coding-client activity

Connect a tool using the settings in **Developer API**. Its connection summary shows recent external responses and requests in flight. In **Monitor & Logs**, expand a row under **Recent API & Coding-Client Activity** for its protocol, model, message and tool counts, response timings, and sampled NVIDIA VRAM headroom. Known client families are inferred from the User-Agent. Generic clients appear as **External client**.

The ledger keeps up to 50 finished requests in memory and discards them when you clear activity or restart BenchLM. It does not save prompts, source code, tool arguments, credentials, or raw User-Agent strings. TTFT is measured from request arrival to the first delivered stream content or tool call. Generation speed uses llama-server timing when available. Eligible streams without upstream timing show an estimate marked with ≈. Demo requests are labeled and excluded from performance medians. VRAM is a device-wide headroom sample (cached for up to three seconds), and unavailable values are shown as a dash or “unavailable.”

With BenchLM running, use `benchlm diagnostics --port 4141` for aggregate activity counts and medians alongside the existing diagnostics. Pass the server's actual loopback port if it differs. When the server is unavailable or the request cannot be authenticated, the CLI reports the activity source as offline.

## Multi-file Python coding cases

In **Hardware & benchmarks → Case library → New coding case**, attach, drop, or add Python files. **Make a benchmark** can also prefill up to six Python attachments from the current chat. Choose **Editable by model** for one to four files and mark callers or helpers **Read-only caller / helper**. Use qualified check expressions such as `desk.lamp() == 9` when multiple files define similarly named functions. **Test starter code against checks** runs the draft inside the isolated sandbox without inference or saving the case. Individual pass and fail results help distinguish a working reference implementation from a starter that still needs a fix.

```powershell
benchlm case create-coding --name "Signal scale" --prompt "Correct the scale without changing the desk caller." --file scale.py --readonly-file desk.py --check "desk.lamp() == 9" --dry-run
```

Repeat `--file` and `--readonly-file` to add modules. Use `--editable` to select editable targets explicitly. `--dry-run` prints check results to stderr and saves the case after a completed run, even when checks fail. The case ID is printed to stdout. If the sandbox cannot produce a verified result, the command exits without saving.

## Local cases and source inspection

Choose **Solve the festival schedule** to read a two-page programme, a schedule-change memo and a lobby-board image with an installed vision model. Click a citation to inspect the cited page or image. Text PDFs support original-page previews. Scans need an image attachment. Chat history retains sources for follow-up questions and Markdown exports retain the references.

**Make a benchmark** saves either exact field-value checks (`field = expected answer`) for document/image Q&A or AST-validated **Python coding assertions** (`expr == expected`, `assert ...`, or `raises ValueError: ...`) from a chat or directly via **Hardware & benchmarks → Case library → New coding case**. Expected values and Python assertions are withheld from the model during inference, and coding cases execute exclusively inside the isolated sandbox. Choose one or two installed models to compare side by side; BenchLM records checks, submitted answers/patches, elapsed time, and sampled whole-GPU peak usage, generating an assertion-based comparison takeaway. The recommended setup has the lowest median peak among observed configurations that passed every recorded run of the selected case and met any measured headroom target. The tuning menu lets you reserve GPU memory for other apps. The reserve is a planning target and live headroom varies with other processes.

Exporting a bundle includes a case fingerprint and redacted results. Built-in cases replay by version. To share a custom runnable case, explicitly include its question, checks and source contents. Imported figures appear as unverified community reports and are excluded from local recommendations. All exchange uses local files.

```powershell
python -m pip install -e .
python benchlm.py eval-vision --variant saturday
python benchlm.py case list
python benchlm.py case run night-signals-v1/matinee qwen2.5-vl-7b --reserve-gb 4
python benchlm.py case create-coding --name "Duration parser" --prompt "Write parse_duration(text: str) -> int in solution.py returning total minutes for strings like '1h 30m' or '45m', raising ValueError on negative or empty inputs." --check "parse_duration('1h 30m') == 90" --check "parse_duration('45m') == 45" --check "raises ValueError: parse_duration('-5m')"
python benchlm.py case export night-signals-v1/saturday festival.json
python benchlm.py case import festival.json
```

## Multi-Task Coding Benchmark (`eval-coding` v2)

BenchLM includes a reproducible three-task coding suite (**`night-signals-ops` v2.0.0**) designed to answer whether a local model on your PC can handle realistic software maintenance and what it costs in wall time and GPU memory:

1. **`single_file_bugfix`** (`box_office.py`) — Fix inclusive discount threshold boundaries (`>=`), voucher clamping, and negative-input validation.
2. **`multifile_refactor`** (`venue_rules.py` + `booking.py`, read-only `festival_desk.py`) — Extract venue fee and capacity policy across two modules while preserving an existing caller contract.
3. **`edge_case_algorithm`** (`scheduler.py`) — Repair an optimal festival itinerary selector across unsorted screenings, exact walking handoffs, symmetric/missing routes, and deterministic tie-breakers.

### Scoring semantics, report storage, and execution isolation

- **Independent scoring:** Each task runs in a fresh ephemeral workspace with authoritative grading tests kept outside the editable directory (`RX`-only ACL). Editing tests, read-only callers, or paths outside the task allowlist is rejected as an `invalid_edit`.
- **Windows execution prerequisite & boundary:** On Windows 10/11, live grading runs inside a zero-capability **Windows AppContainer** (`PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES`) paired with a **Windows Job Object** (512 MiB memory cap, process cap, UI isolation, 10 s per-run timeout). Outbound/loopback network access and reads/writes to user directories (`~/.benchlm`, project repos, chats, profiles, models) are blocked by the Windows kernel. If verified isolation is unavailable on a host, BenchLM preserves generated patches for inspection and marks execution as unavailable instead of running untrusted code directly.
- **Reports & historical compatibility:** Versioned JSON reports save to `~/.benchlm/evals/` (or `%BENCHLM_HOME%\evals`). Each report records per-task pass/fail, attempts, check-level diagnostics, model load time, total wall time, time-to-green, effective settings, and sampled whole-GPU peak VRAM (`null` / `unmeasured` when unavailable, never `0`). Historical v1 single-task reports (`private_repo_ledger_fix` v1.0.0) remain readable in the UI and CLI without being reinterpreted as 3-task v2 suite passes. Scoped setup recommendations require passing all 3 tasks (`3/3`) on `llama-server` on this installation while meeting any configured VRAM headroom target.

```powershell
# Run the full 3-task v2 coding suite on one model
python benchlm.py eval-coding qwen2.5-coder-7b

# Compare two installed models back-to-back on the same suite version
python benchlm.py eval-coding qwen2.5-coder-7b --compare qwen3-30b-a3b

# Iterate on a single task or set a GPU headroom target
python benchlm.py eval-coding qwen2.5-coder-7b --task multifile_refactor --reserve-gb 2

# View saved coding benchmark history (v2 suites, single tasks, and legacy v1 runs)
python benchlm.py eval-coding --history
```

## Core Capabilities

- **One Authoritative Compatibility Manifest** ([manifest.json](benchlm/manifest.json)) — Single source of truth for CLI, Desktop UI, API, and recommender (`tested` / `packaged` / `experimental` backend matrix, download + scratch space, vision sidecar metadata).
- **One-Command Engine Bootstrap (`benchlm setup`)** — Resolves and installs the matching official prebuilt `llama.cpp` (`llama-server`) binary for your OS and GPU (`cuda`, `metal`, `vulkan`, `cpu`) into `~/.benchlm/bin`.
- **Deterministic First-Run Recommendation (`benchlm recommend`)** — Recommends a single best-fit model and practical context for your workload (`coding`, `chat`, `vision`), showing VRAM, RAM, SSD, and total disk footprint before downloading.
- **Tiered Memory Planner (`benchlm plan`) & GQA-Aware GGUF Inspector (`benchlm inspect`)** — Parses local `.gguf` v2/v3 headers (`block_count`, `head_count`, `head_count_kv`, `context_length`) and computes GPU VRAM → System RAM → SSD `--mmap` splits with configurable context and KV-cache quantization (`f16`, `q8_0`, `q4_0`).
- **Dual Local APIs + Streaming Desktop UI (`benchlm run`)** — Serves a desktop workbench (`http://127.0.0.1:4141`, or chromeless `--app` window on Windows) with live GPU VRAM / System RAM telemetry, single-slot full-context KV prefix caching (`-np 1 --cache-reuse 256`), Markdown + live HTML/SVG preview, Stop Generation with instant upstream slot abort, **OpenAI-compatible** `/v1/chat/completions` (SSE + vision + tools), and **Anthropic-compatible** `/v1/messages` (live SSE + `tool_use` + `/v1/messages/count_tokens`).
- **Queued Resumable Multi-Artifact Downloader (`benchlm pull`, `benchlm rm`)** — Downloads main GGUF weights + vision `mmproj` projectors with pinned SHA-256 hashes, corrupt-partial auto-recovery, pause/resume/delete UI controls, disk-space preflight, and live MB/s + ETA.
- **Local Benchmarks & Redacted Diagnostics (`benchlm bench`, `benchlm diagnostics`)** — Reproducible cold/warm local benchmark runner and credential-redacted diagnostics export.

## Download for Windows

Download the [Windows x64 ZIP](https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip), extract it, and open BenchLM.exe. The ZIP includes the CLI and third-party notices. It uses Microsoft's installed x64 Visual C++ Redistributable and WebView2 Runtime. See WINDOWS-NOTICES.md inside the ZIP for the prerequisite links and the release page for SHA-256 verification.

## Quick start from source

Use Python 3.12 for the tested Windows configuration. In a terminal:

~~~powershell
git clone https://github.com/bryanbans/BenchLM.git
cd BenchLM
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\benchlm.exe run --app
~~~

Follow the setup guide to install the local engine and download a model. Use the Windows build instructions below for the native desktop executable. Keep the server on loopback for personal use.

## Standalone Executables (No Python Required)

BenchLM ships both a **windowed desktop executable** (native WebView2/WKWebView window, zero terminal) and a **standalone terminal CLI executable**:

- **Windows Build:**
  ```powershell
  powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
  ```
  Outputs:
  - `dist\BenchLM.exe` — Double-click Desktop App (zero terminal window)
  - `dist\benchlm-cli.exe` — Standalone Terminal CLI (`dist\benchlm-cli.exe finder`, `hardware`, `calibrate`, `eval-coding`, `run`)

- **Windows Per-User Install (adds `benchlm` to PATH + Start Menu shortcut, no admin required):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File packaging\install_windows.ps1
  ```

- **macOS `.dmg` + CLI Build (run on macOS):**
  ```sh
  sh packaging/build_macos_dmg.sh
  ```
  Outputs `dist/BenchLM-macos.dmg` (`BenchLM.app`) and `dist/benchlm` (CLI).

## Running Tests

```powershell
python -m unittest discover -s tests -v
```

## License

BenchLM source code is distributed under the [MIT License](LICENSE). Retain the copyright and permission notice when redistributing copies or substantial portions of the software.

The engine and model weights are obtained separately. Review the [llama.cpp license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE) and the license on each model’s upstream model card before redistribution or commercial use. Python dependencies and native libraries carry their own licenses. The source distribution and wheel contain the BenchLM application and its assets. A frozen Windows build additionally bundles Python and third-party libraries; redistribution of that build requires the applicable upstream notices.
