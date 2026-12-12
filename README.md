<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Your own personal, powerful AI.<br>Right on your computer.</h1>

<p align="center">
  <strong>A complete local AI workbench. BenchLM picks the right model for your hardware, runs it entirely on your PC, and puts it to work on your documents, your code, and your dev tools.</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <a href="https://github.com/bryanbans/BenchLM/releases"><img src="https://img.shields.io/github/downloads/bryanbans/BenchLM/total?color=2f81f7" alt="Downloads"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20x64-0078D6" alt="Platform: Windows x64">
  <img src="https://img.shields.io/badge/inference-local%20by%20default-2ea043" alt="Local by default">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT License"></a>
  <a href="https://github.com/bryanbans/BenchLM/stargazers"><img src="https://img.shields.io/github/stars/bryanbans/BenchLM?style=social" alt="GitHub stars"></a>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><strong>⬇ Download for Windows x64</strong></a>
  &nbsp;·&nbsp;
  <a href="#up-and-running-in-3-steps"><strong>Up and running in 3 steps</strong></a>
</p>

<p align="center">
  <a href="#why-benchlm">Why BenchLM</a> &nbsp;·&nbsp;
  <a href="#projects">Projects</a> &nbsp;·&nbsp;
  <a href="#guided-workflows">Guided workflows</a> &nbsp;·&nbsp;
  <a href="#claude-code">Claude Code</a> &nbsp;·&nbsp;
  <a href="#codex-cli">Codex CLI</a> &nbsp;·&nbsp;
  <a href="#terminal-workspace">Terminal</a> &nbsp;·&nbsp;
  <a href="#see-it-in-action">Demos</a> &nbsp;·&nbsp;
  <a href="#what-you-can-do">Features</a> &nbsp;·&nbsp;
  <a href="#smart-secure-safe">Smart, Secure, Safe</a> &nbsp;·&nbsp;
  <a href="#what-can-my-pc-run">What can my PC run?</a> &nbsp;·&nbsp;
  <a href="docs/benchmarks/8-12-gib.md">Benchmarks</a>
</p>

<p align="center">
  <sub>Free and open source (MIT) &nbsp;·&nbsp; No account, no subscription, no message limits &nbsp;·&nbsp; Works fully offline after setup</sub>
</p>

<br>

<p align="center">
  <img src="docs/images/workbench-showcase.png" alt="BenchLM Desktop Studio with local vision, sandboxed Python, Private Spaces, and live HTML/SVG preview" width="1080">
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pillars-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/pillars-light.svg">
    <img src="docs/images/pillars-light.svg" width="1080" alt="Chat and Reason, Code and Build, Images and Files">
  </picture>
</p>

<a id="why-benchlm"></a>
## Most local AI apps give you a chat box. BenchLM gives you a workbench.

Getting real work out of a local model usually means guessing which model fits your GPU, tuning runtime flags, and stitching together separate tools for documents, code, and your editor. BenchLM handles all of it in one app.

- **No guesswork about hardware.** BenchLM reads your GPU, RAM, and disk, recommends a model that will actually run, and shows the download size and memory fit before you commit.
- **Run models bigger than your GPU.** It spreads large models across GPU, system RAM, and SSD, and the first time a model spills into RAM it times its own placement against llama.cpp's built-in fit and keeps the faster one. A 30B mixture-of-experts model ran at about 41 tokens per second within a 12 GiB VRAM budget in the [v0.8.1 benchmarks](docs/benchmarks/8-12-gib.md).
- **Answers grounded in your files.** Ask questions across PDFs, Word documents, spreadsheets, and email. Start a local vision model to read scanned PDF pages too. Click a citation to verify the answer against the original page.
- **Code that runs, not just code that prints.** Generated apps open in a live preview, and Python runs in a locked-down sandbox with the output right in the chat.
- **One local model for all your tools.** Claude Code, Codex CLI, Continue, Cline, and Aider connect through built-in OpenAI- and Anthropic-compatible APIs.
- **Private by design.** BenchLM runs inference on your machine. Turn on Offline Lock to block BenchLM’s internet access after setup.

---

## Projects

Choose **Basic** for everyday work or **Power** for development. Switch modes in Studio or Projects without losing the current draft.

| When you need to… | Start here |
| --- | --- |
| Prepare for a meeting or study a reading | **Chat → Everyday tasks**. Attach files or explore **Sample files** first. |
| Turn notes into owners and deadlines | **Projects → Turn notes into action items** in Basic. Paste notes or insert a text excerpt. |
| Find a smaller vision model | **Models → Images & scans → Smallest first**. Power also shows memory placement and estimated or measured speed. |
| Review a change before merging | **Projects → Power → Git diff → Expand**. Insert a selected excerpt for review. |
| Jump to another task | Use **Find** or **Ctrl / Cmd + K** inside Projects. |

Open **Projects** in Studio to keep working while a reply runs. Start in Scratch or open a trusted local folder. Queue a follow-up, switch threads, and fork a promising answer without losing the original conversation.

- Browse files, insert selected text, inspect a Git diff, or create a separate worktree for a change.
- Use the current local model or approve a run through an installed Codex or Claude Code CLI.
- In Power, choose **Auto review** for a second pass or **Swarm** for parallel proposal and risk analysis followed by a synthesis.

Local is the default. **External CLIs can send project data to their configured providers and may incur charges.** They require approval and Offline Lock off. Projects saves history and is disabled in Private mode.

[Projects guide, permissions and recovery](docs/PROJECTS.md)

<a id="guided-workflows"></a>
## Start with a guide

Open **Guides** in the desktop app. Pick a task in **Basic**, or use **Power** for full tuning, diagnostics, and benchmark details.

- **Connect a coding tool.** Copy the local setup for Codex CLI or Claude Code and check that BenchLM served a real response.
- **Ask about files.** Use PDFs, scans, or Office documents. Start a vision model and retry a scan with your draft intact. Click a citation to check the original page.
- **Run a benchmark.** Test one model or compare two on the same case. See which checks passed, how long each run took, and how much GPU memory it used when measured.

<p align="center">
  <img src="docs/images/guided-benchmark-demo.gif" alt="BenchLM in Basic mode opens Run a benchmark, runs the same invoice check on two local models, and shows that both passed with different runtimes and peak GPU memory." width="1000">
</p>

*Two local models on the same sample invoice check. Waiting is shortened.*

[Use the desktop guides](docs/GUIDE.md#guided-workflows)

---

<a id="claude-code-on-your-own-gpu"></a>
## Run Claude Code or Codex CLI on your own GPU

Start a local coding model in BenchLM and connect either client over loopback. **Monitor & Logs** shows API activity, tool-call counts, and GPU headroom.

### Claude Code

Use BenchLM's Anthropic-compatible Messages API. With Qwen2.5 Coder 7B running, launch Claude Code from PowerShell.

```powershell
$env:ANTHROPIC_BASE_URL = "http://127.0.0.1:4141"
$env:ANTHROPIC_AUTH_TOKEN = "benchlm-local"
claude --model qwen2.5-coder-7b
```

If you set an API key in BenchLM, use it in place of `benchlm-local`. [Anthropic tool-call benchmark](docs/benchmarks/8-12-gib.md#tool-call-follow-up-in-v081)

### Codex CLI

Use BenchLM's OpenAI Responses API. With Qwen3 30B-A3B running, add this to `~/.codex/config.toml` and run `codex` from your project folder.

```toml
model = "qwen3-30b-a3b"
model_provider = "benchlm"
model_reasoning_effort = "none"
web_search = "disabled"

[model_providers.benchlm]
name = "BenchLM"
base_url = "http://127.0.0.1:4141/v1"
wire_api = "responses"
```

Verified with Codex CLI reading a Python file, editing it, and running its unit test using a local model. [Codex setup and verification](docs/GUIDE.md#codex-cli)

<p align="center">
  <img src="docs/images/codex-local-demo.gif" alt="Codex CLI reads a Python discount function, corrects the percentage calculation, and passes its unit test. BenchLM’s activity monitor shows the local OpenAI Responses tool calls." width="1000">
</p>

*Selected output from a real Codex CLI run with Qwen3 30B-A3B. Waiting is shortened.*

Continue, Cline, Aider, and the OpenAI SDKs can also connect to BenchLM. [Coding tool setup](docs/GUIDE.md#connect-coding-tools)

---

<a id="see-it-in-action"></a>
## See it in action

<a id="chat-with-your-documents-completely-offline"></a>
### Ask a scanned PDF a question, completely offline

With Offline Lock on and a local vision model running, attach a scan and ask a question. Click the page citation to compare the OCR text with the original scan. [Read scanned PDFs](docs/GUIDE.md#read-a-scanned-pdf-locally)

<p align="center">
  <img src="docs/images/offline-pdf-demo.gif" alt="With Offline Lock on, BenchLM reads an image-only festival PDF, answers where and when an inspection takes place, and opens the OCR text and original scan from the citation." width="1050">
</p>

*Image-only sample PDF. Waiting is shortened.*

### Build an app in chat and use it immediately

Ask BenchLM to build **Orbit Lab**, an interactive spacecraft simulator. In **Live Preview**, raise the launch speed to turn a closed orbit into an escape trajectory, then lower it to bring the orbit back.

<p align="center">
  <img src="docs/images/orbit-lab-demo.gif" alt="BenchLM generates Orbit Lab in chat. Moving the launch-speed slider in Live Preview changes the spacecraft’s flight path from a closed orbit to an escape trajectory and back." width="1060">
</p>

*Qwen2.5 Coder 7B built the interface around a supplied orbit calculation. Captured locally with Offline Lock on.*

---

<a id="what-you-can-do"></a>
## What you can do

### 💬 Chat, reason, and learn
- **Leading open models, unlimited.** Run **Qwen 3**, **DeepSeek-R1**, **Gemma 3**, **Llama 3.3**, or any compatible `.gguf` model. No caps, no rate limits, no account.
- **Assistants tuned for the task.** Switch between an everyday assistant, a personal tutor that quizzes you from your own notes, and modes that draft questions or find gaps in a plan.
- **Second opinions on demand.** Send the same question to a second local model and see exactly where the answers differ.

### 💻 Code and build
- **Live preview.** Generated HTML, CSS, Canvas, and SVG apps run side by side with the chat.
- **Sandboxed Python.** Run analysis and scripts safely and see the results inline.
- **Local coding APIs.** Connect **Codex CLI** over OpenAI Responses or **Claude Code** over Anthropic Messages. Continue, Cline, and Aider can connect through Chat Completions. **Monitor & Logs** shows client activity and available performance metrics.

### 🖼️ Images and documents
- **Local vision.** Screenshots, mockups, photos, charts, and diagrams. Read the text, explain the layout, or debug what's on screen with **Qwen 2.5 VL** or **Gemma 3 Vision**.
- **Real file support.** **`.pdf`**, **`.docx`**, **`.xlsx`**, **`.csv`**, **`.eml`**, Markdown, and source code, with clickable page-level citations.
- **Scanned PDFs.** A running local vision model can read up to eight pages without selectable text per import. OCR text keeps its original page number and preview in chat and Private Spaces.
- **Private Spaces.** Keep each project's files in its own searchable workspace, then pin key findings to a printable brief. Sample Spaces are built in so you can try it in one click.
- **MCP connectors.** Pull context from a local folder or a trusted local MCP server, and preview it before it reaches the model. [Set up a connector](docs/GUIDE.md#use-an-mcp-connector)

---

<a id="smart-secure-safe"></a>
## Smart. Secure. Safe.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/smart-secure-safe-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/smart-secure-safe-light.svg">
    <img src="docs/images/smart-secure-safe-light.svg" width="1080" alt="Smart hardware planning, Secure 100% local execution, Safe sandboxed code and verified weights">
  </picture>
</p>

### 🧠 Smart: tuned to your hardware
- **Bring your own GGUF.** Open any `.gguf` from disk. Before it launches, BenchLM checks the file for a complete download, a supported architecture and format, its tokenizer, the vision projector it needs, and whether it fits your memory. If it can't run, you get the exact reason and the next step. [How it works](docs/GUIDE.md#open-your-own-gguf)
- **Automatic setup.** Detects **NVIDIA GPUs, Apple Silicon, AMD and Intel GPUs on Windows, or CPU-only** systems and picks the model, quantization, cache precision, and context length that fit.
- **GPU and RAM working together.** BenchLM can offload part of a larger model to system RAM and reserve GPU memory for other apps. In one matched test on an RTX 5070 Ti, Qwen3 30B-A3B processed an 8K-token prompt at **3,241 tokens/sec**, up from **1,577**, with generation speed about the same. [v0.8.5 measurements](https://github.com/bryanbans/BenchLM/releases/tag/v0.8.5)
- **Your choice of quality or speed.** **Quality** is the default. **Balanced** and **Max Speed** trade some precision for lower memory use. [Compare them on your machine](docs/GUIDE.md#performance-profiles).
- **Honest benchmarks.** Measure decode and prefill speed, latency, and VRAM yourself, or read the [published results](docs/benchmarks/8-12-gib.md). They compare BenchLM with llama.cpp on coding, tool calls, and long prompts, and they include the runs BenchLM lost. Filter every tested configuration by GPU, VRAM, OS, model, and context in the [hardware lookup](docs/GUIDE.md#look-up-tested-configurations).

<details>
<summary><strong>See the GGUF check catch a missing vision projector</strong></summary>

<p align="center">
  <img src="docs/images/gguf-projector-demo.gif" alt="BenchLM checks a local vision GGUF, reports that its projector is missing, and confirms that image input is enabled after the matching projector is supplied." width="1050">
</p>

*BenchLM explains which companion file enables image input, then checks the pair again.*

</details>

<details>
<summary><strong>Compare two models side by side</strong></summary>

<br>

[![Comparing two local models side by side in BenchLM](docs/images/model-comparison.png)](docs/images/model-comparison.png)

*Test two local models on the same tasks and compare speed, memory, and pass rates. [Learn more](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2).*

</details>

### 🔒 Secure: your data stays on your machine
- **Local by default.** Built-in models run on `127.0.0.1` without an account. Optional external project agents use their own provider settings.
- **Offline Lock.** Blocks non-loopback connections in the Python process and disables external project agents. It cannot firewall other processes.
- **Private Sessions.** Chat without saving any history to disk.

### 🛡️ Safe: guardrails you don't have to think about
- **Locked-down code execution.** AI-generated Python runs in an OS-level sandbox (Windows AppContainer, Linux `bwrap`, or macOS `sandbox-exec`) with no network, no access to your files, and a 512 MiB memory cap. Isolated Python execution is unavailable in the packaged macOS and Ubuntu previews.
- **Verified downloads.** Every catalog model is checked against a pinned SHA-256 checksum. Interrupted downloads resume automatically.
- **Built-in redaction.** Mask Social Security numbers, account numbers, emails, and phone numbers before you share a brief.

---

## Up and running in 3 steps

1. **Download and unzip** the **[latest Windows x64 release](https://github.com/bryanbans/BenchLM/releases/latest)** (`BenchLM-<version>-windows-x64.zip`). No Python or command line needed.
2. **Open `BenchLM.exe`.** Guided setup installs the engine and downloads a model that fits your hardware.
3. **Start working.** Open **Guides** to connect a coding tool, ask about files, or run a benchmark. BenchLM’s built-in inference and document workflows run offline after setup.

Windows x64 is the published desktop download. macOS Apple Silicon and Ubuntu 24.04 packages are available as CI previews, with physical-hardware validation still pending. [Platform preview and validation status](docs/PLATFORM-VALIDATION.md)

<a id="what-can-my-pc-run"></a>
### What can my PC run?

| Your PC | Runs fully on the GPU | Also runs across GPU + system RAM |
| :--- | :--- | :--- |
| **8 GB GPU · 16 GB RAM** | Qwen 2.5 Coder 7B | DeepSeek-R1 14B, Gemma 3 12B Vision |
| **8 GB GPU · 32 GB RAM** | Qwen 2.5 Coder 7B | DeepSeek-R1 14B, Gemma 3 12B Vision, Qwen 3 30B MoE, Qwen 2.5 Coder 32B |
| **12–16 GB GPU · 32 GB RAM** | Qwen 2.5 Coder 7B, DeepSeek-R1 14B, Gemma 3 12B Vision | Qwen 3 30B MoE, Qwen 2.5 Coder 32B |
| **16 GB GPU · 64 GB RAM** | Qwen 2.5 Coder 7B, DeepSeek-R1 14B, Gemma 3 12B Vision | Qwen 3 30B MoE, Qwen 2.5 Coder 32B, Llama 3.3 70B |
| **24 GB GPU · 64 GB RAM** | Everything up to Qwen 3 30B MoE and Qwen 2.5 Coder 32B | Llama 3.3 70B |

Fits come from BenchLM's own planner. Check any machine with `benchlm-cli finder --vram 12 --ram 32`. Measured speeds in the v0.8.1 runs: Qwen 2.5 Coder 7B generated about **140 tokens per second** within an 8 GiB VRAM budget, and Qwen 3 30B MoE about **41 tokens per second** within 12 GiB. Those runs used an RTX 5070 Ti capped to those budgets with 64 GB of system RAM, so a card with that much memory will usually run somewhat slower. [Full results](docs/benchmarks/8-12-gib.md)

<a id="models"></a>
### Ready-to-run models *(or bring your own GGUF)*

| Model | Strengths | Download | Best for |
| :--- | :--- | ---: | :--- |
| **Qwen 2.5 Coder 7B** | Code · Chat | 3.55–5.08 GB | Fast everyday coding on most GPUs |
| **Qwen 2.5 VL 7B** | Vision · Chat | 5.15 GB + vision add-on | Screenshots, photos, diagrams, and text in images |
| **Gemma 3 12B Vision** | Vision · Chat · Code | 7.60 GB + vision add-on | Detailed image understanding and writing |
| **DeepSeek-R1 Distill 14B** | Reasoning · Code · Chat | 8.37 GB | Step-by-step reasoning, math, and hard debugging |
| **Qwen 3 30B-A3B (MoE)** | Code · Chat | 17.28 GB | 30B-class answers at small-model speed |
| **Qwen 2.5 Coder 32B** | Code · Chat | 18.49 GB | Serious software engineering across GPU and RAM |
| **Llama 3.3 70B** | Chat · Code | 39.60 GB | Maximum capability using GPU, RAM, and SSD |

See the [compatibility guide](docs/GUIDE.md#hardware) and the [macOS Apple Silicon and Ubuntu package previews](docs/PLATFORM-VALIDATION.md).

---

## Terminal workspace

Run BenchLM entirely in your terminal. Use **Chat**, **Models**, **Activity**, **Logs**, and **Connect** to start a local model, stream replies, and watch what the engine is doing.

```powershell
.\benchlm-cli.exe terminal
```

If you installed the Python package, use `benchlm terminal`. Press **Tab** to switch views. In **Models**, press **Enter** to take the suggested setup step. Add `--attach` to chat with or monitor a server that’s already running. [Terminal guide](docs/GUIDE.md#terminal-workspace)

<img src="docs/images/terminal-activity.png" alt="BenchLM Terminal Activity view showing a completed local request, GPU memory, system RAM, and response timings" width="960">

---

## For developers

Every release includes `benchlm-cli.exe`, or run from source:

```powershell
# Clone and launch the desktop app from source (Python 3.10+)
git clone https://github.com/bryanbans/BenchLM.git
cd BenchLM
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\benchlm.exe run --app
```

- **[Connect Claude Code, Continue, Cline, and Aider](docs/GUIDE.md#connect-coding-tools)** using the local OpenAI `/v1` and Anthropic `/v1/messages` APIs
- **[Technical guide](docs/GUIDE.md)** covering hardware, memory planning, benchmarks, and the CLI
- **[Sample workflows and files](examples/README.md)** for multi-file Spaces, tutoring, and checklists
- **[Release notes and SHA-256 checksums](https://github.com/bryanbans/BenchLM/releases/latest)**

---

## Support BenchLM

Help keep BenchLM free and open source. A coffee supports development and testing on more hardware.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000)](https://buymeacoffee.com/bryanbans)

**Sponsorships, hardware partnerships, and collaborations** · [Bryan Bans on GitHub](https://github.com/bryanbans) · [Bryan Bans on LinkedIn](https://www.linkedin.com/in/bryanbans/)

<p align="center">
  <strong>Private, capable AI on hardware you already own.</strong><br>
  ⭐ Star the repo if BenchLM is useful to you &nbsp;·&nbsp;
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>
