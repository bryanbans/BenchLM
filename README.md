<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Turn the PC you already own<br>into a private AI powerhouse.</h1>

<p align="center">
  <strong>Stop guessing which models fit. Stop settling for slow defaults.</strong><br>
  From everyday laptops to high-end GPU rigs, BenchLM tunes local AI to your exact hardware,<br>
  proves every speedup, and powers cited PDFs, sandboxed apps, Claude Code &amp; Codex CLI.<br>
  <strong>Smart. Safe. Secure. Completely yours.</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/inference-100%25%20local%20%26%20offline-2ea043" alt="100% local and offline">
  <a href="#coding-tools"><img src="https://img.shields.io/badge/APIs-OpenAI%20%2B%20Anthropic-267973" alt="OpenAI and Anthropic compatible APIs"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT License"></a>
</p>

<p align="center">
  <strong><a href="https://github.com/bryanbans/BenchLM/releases/latest">Download for Windows x64</a></strong> ·
  <a href="#quick-start">60-Second Start</a> ·
  <a href="#why-benchlm">Why BenchLM</a> ·
  <a href="#coding-tools">Claude Code &amp; Codex CLI</a> ·
  <a href="docs/README.md">User Guide</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

<a id="see-it-in-action"></a>

![BenchLM Studio showing Optimize My PC comparing local speed, latency, and accuracy across settings alongside Private Spaces, Projects, Workflows, and Coding APIs.](docs/images/optimize-my-pc.png)

<p align="center">
  <em>One app for desktop and terminal. No Python, no Docker, no cloud, no subscription. Every speedup is proved on your own hardware—with accuracy verified.</em>
</p>

---

<a id="why-benchlm"></a>
<a id="what-benchlm-does"></a>
<a id="what-you-can-do"></a>

## Why BenchLM?

Most local AI tools make you guess which model fits, hand you opaque defaults, and stop at a bare chat box. Whether you're running on an everyday laptop or pushing a dedicated GPU workstation, BenchLM is built to deliver the **fastest trustworthy local AI experience your hardware can sustain**—and the studio to actually use it every day.

| Pillar | What you get out of the box |
| --- | --- |
| **1. Measured Performance, Not Guesswork** | Inspects your CPU, RAM, GPU, and VRAM, plans GPU/CPU layer placement, and benchmarks speed, first-token latency, sustained stability, memory peaks, and real checks on *your* PC. Compare settings side by side and restore any passing setup. |
| **2. Private Document & Knowledge Studio** | Drop in PDFs, Word, Excel, CSV, email, or synced local folders. Get clickable page citations, offline scanned-PDF OCR, **Strict** &amp; **Research** evidence modes, explicit **Private Memory**, **Working Briefs**, and **Scheduled Workflows**. |
| **3. Build, Sandbox & Connect Coding Agents** | Preview generated HTML/JS apps live beside chat, run Python inside a **Windows AppContainer sandbox**, coordinate **Multi-Agent Projects** with Git diffs and worktrees, and power **Claude Code, Codex CLI, Continue, Cline, and Aider** via local OpenAI + Anthropic APIs. |
| **4. Offline-First & Verifiably Private** | Loopback-only (`127.0.0.1`) by default, socket-level **Offline Lock**, RAM-only **Private Sessions**, 1-click local PII redaction, and SHA-256 verified catalog downloads. |

---

<a id="quick-start"></a>
<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>

## Up and running in 60 seconds

1. **[Download BenchLM 0.16.0 for Windows x64](https://github.com/bryanbans/BenchLM/releases/download/v0.16.0/BenchLM-0.16.0-windows-x64.zip)**, unzip, and launch `BenchLM.exe`—no Python or CUDA toolkit required. ([Verify checksum](docs/guide/start.md))
2. **Run the Setup Wizard** to detect your hardware, install the local `llama.cpp` engine, pick a model sized for your PC (or open any GGUF you already own), and verify your first reply.
3. **Benchmark, optimize, and start working.** Run a local baseline, compare tuning presets in **Optimize My PC**, and jump straight into Chat, Private Spaces, Projects, or your favorite coding CLI.

> Switch anytime between **Basic** (clean everyday experience) and **Power** (hardware planner, benchmarks, telemetry, logs, Projects, and API controls). Reopen **Setup wizard** from the sidebar whenever your hardware or needs change. Once your engine and model are installed, you can work completely offline.
>
> **[Release notes &amp; Python packages](https://github.com/bryanbans/BenchLM/releases/tag/v0.16.0)** · **[User guide](docs/README.md)** · **[Apple Silicon &amp; Ubuntu previews](docs/PLATFORM-VALIDATION.md)** *(packaged previews do not yet include isolated Python execution)*

---

<a id="benchmark-your-own-pc"></a>
<a id="compare-a-tuning-preset-with-your-baseline"></a>
<a id="track-performance-across-sessions"></a>
<a id="benchmarks"></a>
<a id="what-can-my-pc-run"></a>
<a id="models"></a>

## 1. Benchmark & optimize for *your* PC

Speed means nothing if a faster setting silently breaks answers or starves the rest of your desktop. BenchLM pairs **generation speed, first-token delay, startup time, and peak RAM/VRAM** with **pass/fail accuracy checks**—so you can see every trade-off before applying a change.

- **Benchmark My PC:** Run a **Quick** baseline (9 replies) or a **1-minute / 5-minute Sustained** test to catch thermal throttling, latency drift, or memory pressure. BenchLM highlights bottlenecks first and tracks up to 100 runs locally in **Benchmark History** so you can compare across builds and restore passing settings in one click.
- **Placement screening (source build)** runs five pairs with the same installed model. Compare stock auto-fit and BenchLM startup settings, warm reply times, exact-answer checks, and system memory peaks. A missed check rules out a speed win.
- **Optimize My PC:** Automatically tests context sizes, KV cache precision, CPU threads, and GPU/RAM splits for Everyday Chat or Coding, then lets you retest any passing preset head-to-head against your baseline.
- **Bring Your Own Task:** Turn any document question or Python bug into a repeatable local benchmark (**Make a benchmark** in Power mode) and score two installed models side by side.

![Benchmark history compares quick runs across builds with separate timings, memory readings, and checks.](docs/images/benchmark-history.png)

### Speed and correctness can point to different models

In our [published 8–12 GiB coding comparison](docs/benchmarks/8-12-gib.md) on one workstation (RTX 5070 Ti with 8 GiB and 12 GiB software VRAM budgets), the smaller 7B model ran **3.3× faster**, yet only the larger 30B MoE model passed the multi-file coding task under BenchLM's placement plan:

| Model | VRAM budget | Peak VRAM | Decode | Coding | Multi-file | Tools |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Qwen 2.5 Coder 7B | 8 GiB | 7.40 GiB | **140.7 tok/s** | 1/3 | Fail | 1/2 |
| Qwen 3 30B-A3B (MoE) | 12 GiB | 9.92 GiB | 42.8 tok/s | **2/3** | **Pass** | 1/2 |

*Both runs used Q4_K_M weights and FP16 cache on Windows 11 with 64 GB RAM; the v0.8.1 follow-up passed both OpenAI and Anthropic tool checks. [See the full protocol and results](docs/benchmarks/8-12-gib.md) or browse tested setups in **Hardware Lookup**.*

<details>
<summary><strong>CLI benchmarking, sustained tests &amp; custom model comparisons</strong></summary>

Run local quick or sustained benchmarks from the terminal (`.\benchlm-cli.exe` on Windows):

```sh
# Quick baseline with redacted JSON export
benchlm bench-hardware qwen2.5-coder-1.5b --export result.json

# 1-minute or 5-minute sustained stability check (60 or 300 seconds)
benchlm bench-hardware qwen2.5-coder-1.5b --duration 60 --export sustained.json
```

- **Sustained reports** split the timed window into thirds to flag speed drops, latency increases, or memory growth, and verify accuracy checks before and after the run.
- **Redacted exports** exclude device names, paths, prompts, and replies so you can review and optionally [submit a public hardware report](https://github.com/bryanbans/BenchLM/issues/new?template=hardware-benchmark.yml).
- **Custom comparisons:** Open **Guides → Run a benchmark** to score two installed models on the same invoice or Python test suite.

![Two local models pass the same invoice checks with different runtimes and memory use.](docs/images/guided-benchmark-demo.gif)

[Full benchmarking &amp; optimization walkthrough](docs/guide/models.md#benchmark-and-tune-your-pc)

</details>

---

<a id="model-routing"></a>

## 2. Hardware-aware automatic routing

Keep working in **one conversation** as your task shifts. With **Model → Automatic**, BenchLM inspects your question, your attached files, your local coding scores, and live free VRAM/RAM—and picks the right installed model automatically.

| What you ask | What BenchLM picked | Why |
| --- | --- | --- |
| *"What is the capital of Japan?"* | **Qwen 2.5 Coder 7B** | Fast, lightweight model handles short everyday questions immediately. |
| A follow-up Python coding task | **Qwen 3 30B-A3B** | Scored higher on local coding checks on this PC (2/3 vs. 1/3). |
| *"When do doors open?"* on a scanned PDF | **Qwen 2.5 VL 7B** | Detected no selectable text and routed to an installed vision model + projector. |

Choose **Automatic**, **Fastest**, **Highest Quality**, or **Manual** beside the message box—and expand the model badge anytime to see *why* a model was chosen and how it was placed in memory. [How routing works](docs/GUIDE.md#model-routing)

---

<a id="chat-with-your-documents-completely-offline"></a>
<a id="document-analysis"></a>
<a id="evidence-based-answers"></a>
<a id="living-knowledge-base"></a>
<a id="private-memory"></a>
<a id="automated-ai-workflows"></a>

## 3. Ask your files, verify every citation & automate reports

Turn PDFs, Word docs, Excel workbooks, CSVs, emails, Markdown, and code into a searchable **Private Space**—with clickable `[Source: file, p. X]` citations that jump straight to the original page.

![Basic mode opens the Ridgeway Builders sample, calculates the crew standby overrun, opens the cited sheet and pins the answer to a Working Brief.](docs/images/standby-demo.gif)

- **Evidence-based response modes:** Switch between **General**, **Grounded** (prioritizes your files), **Strict** (returns only quoted passages with page links, or declines), and **Research** (flags contradictions and missing details across sources). [Evidence guide](docs/guide/evidence.md)
- **Living Knowledge Base:** Link any local folder to a Private Space for incremental sync, instant keyword search, and optional local CPU embeddings for paraphrase search. [Folder sync guide](docs/guide/files.md#living-knowledge-base) · [2,003-file retrieval check](docs/benchmarks/knowledge.md)
- **Offline Scanned-PDF OCR:** Attach image-only scans and let a local vision model extract text with original page previews and citations.
- **Explicit Private Memory &amp; Working Briefs:** Pin verified findings to a **Working Brief** with 1-click local PII masking, or save preferences and project decisions in **Private Memory**—every note requires your explicit approval before it is ever used. [Privacy &amp; memory guide](docs/guide/privacy.md#private-memory)
- **Automated AI Workflows:** Schedule recurring local reports (like a Friday executive review or daily risk briefing) over a Private Space with dry-run previews, approval gates, change tracking, and Markdown export. [Workflows guide](docs/guide/workflows.md)

<details>
<summary><strong>See Evidence mode, Private Memory, Scheduled Workflows &amp; Offline OCR in action</strong></summary>

![Strict mode shows two sign-off dates with links to the original pages.](docs/images/evidence-strict.png)

![Studio Workflows showing a scheduled review and local execution history.](docs/images/workflows-review.png)

![Memory showing one note in review and one selected for the next message.](docs/images/memory-review.png)

![Studio answers a question from a scanned PDF offline and shows the source page.](docs/images/offline-pdf-demo.gif)

[Try the built-in sample Spaces](examples/README.md) · [Connect a local MCP folder or server](docs/GUIDE.md#use-an-mcp-connector)

</details>

---

<a id="build-and-test"></a>
<a id="projects"></a>

## 4. Build apps, sandbox Python & review code with agent teams

BenchLM isn't just for chatting about code—it gives you a safe local workbench to **preview, execute, compare, and review** software.

![BenchLM Studio shows local JavaScript beside an interactive meteor photography planner. Moving the exposure slider changes how many frames fit in ten minutes.](docs/images/nightshift-demo.gif)

- **Live HTML/CSS/JS Split Preview:** Render interactive apps, charts, and SVG tools right beside chat in a CSP-locked split pane. [Try the Nightshift example](examples/nightshift/README.md)
- **Windows AppContainer Python Sandbox:** Run AI-generated Python in one click inside a zero-capability OS AppContainer with **zero network access**, **zero user-folder access**, and bounded memory. [Check sandbox isolation](docs/GUIDE.md#check-the-code-sandbox)
- **1-Click Second Opinion:** Cross-check any reply inline against a second installed local model on the same prompt and sources.
- **Multi-Agent Projects (Power mode):** Open a trusted Git repository, inspect live diffs, queue follow-ups, fork threads, or run **Single**, **Auto Review**, or parallel **Swarm** assessments—locally with Offline Lock, or optionally with approved external Codex / Claude Code CLIs in managed Git worktrees. [Projects guide](docs/PROJECTS.md)

<details>
<summary><strong>See Multi-Agent Projects reviewing a Git diff locally</strong></summary>

![Projects expands a Git diff, reviews a timing bug locally, produces a regression assertion and queues a follow-up while another thread runs.](docs/images/projects-demo.gif)

| Workflow | How it runs | Best for |
| --- | --- | --- |
| **Single** | One lead answers once. | Focused review of a diff or bug. |
| **Auto review** | A reviewer checks the draft against the task. | Catching edge cases and missing tests. |
| **Swarm** | Two agents propose fixes and assess risks in parallel; a lead synthesizes. | Comparing approaches before editing. |

</details>

---

<a id="claude-code-on-your-own-gpu"></a>
<a id="coding-tools"></a>

## 5. Power Claude Code, Codex CLI & your editor locally

Keep the terminal and editor workflows you already love. BenchLM exposes local **OpenAI Responses &amp; Chat Completions** (`/v1`) and **Anthropic Messages** (`/v1/messages`) endpoints on `127.0.0.1:4141`, with live request and tool-call telemetry in **Monitor &amp; Logs**.

![Codex CLI fixes a Python discount function and passes its unit test while BenchLM tracks local Responses API calls.](docs/images/codex-local-demo.gif)

*Real Codex CLI session running locally against Qwen3 30B-A3B via BenchLM's Responses API.*

<details>
<summary><strong>Connect Claude Code in 3 lines (PowerShell)</strong></summary>

<a id="claude-code"></a>

```powershell
$env:ANTHROPIC_BASE_URL = "http://127.0.0.1:4141"
$env:ANTHROPIC_AUTH_TOKEN = "benchlm-local"
claude --model qwen2.5-coder-7b
```

If you set a custom API key in BenchLM, use it in place of `benchlm-local`. [Anthropic tool-call benchmark](docs/benchmarks/8-12-gib.md#tool-call-follow-up-in-v081)

</details>

<details>
<summary><strong>Connect Codex CLI (`~/.codex/config.toml`)</strong></summary>

<a id="codex-cli"></a>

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

Verified with Codex CLI reading a Python file, editing it, and passing its unit test locally. [Setup for Continue, Cline, Aider &amp; OpenAI SDKs](docs/GUIDE.md#connect-coding-tools)

</details>

---

<a id="model-fit"></a>

## What can your computer run?

BenchLM inspects your GPU VRAM, system RAM, and disk space before you download a single byte—and lets you **bring your own GGUF** with pre-launch checks for split files, templates, and vision projectors.

| Your PC / task | Great starting models from the verified catalog |
| --- | --- |
| **CPU-only laptop / integrated graphics** | Qwen 2.5 Coder 1.5B or 3B |
| **4–8 GB gaming GPU (coding &amp; chat)** | Qwen 2.5 Coder 3B or 7B (Q3_K_M / Q4_K_M / Q5_K_M) |
| **Reading scans, charts &amp; screenshots** | Qwen 2.5 VL 3B, Qwen 2.5 VL 7B, or Gemma 3 12B Vision |
| **8–12+ GB GPU + 32 GB RAM (reasoning &amp; MoE)** | DeepSeek-R1 Distill Qwen 14B, Qwen 3 30B-A3B, or Qwen 2.5 Coder 32B |

<details>
<summary><strong>Bring your own GGUF &amp; verify vision projectors</strong></summary>

![BenchLM detects a missing projector and enables image input after the companion file is supplied.](docs/images/gguf-projector-demo.gif)

[Open your own GGUF](docs/GUIDE.md#open-your-own-gguf) · [Look up tested configurations](docs/GUIDE.md#look-up-tested-configurations)

</details>

---

<a id="smart-secure-safe"></a>

## Privacy & security you can verify

Local inference needs no account, API key, or cloud relay. Once your engine and weights are installed, you can disconnect completely.

| Protection | How it works |
| --- | --- |
| **Loopback-only by default** | Serves APIs strictly on `127.0.0.1`. Non-loopback binds automatically enforce API key authentication. |
| **Offline Lock** | Blocks all non-loopback sockets inside BenchLM's Python process and pauses external Projects runs. |
| **Private Session** | Keeps temporary chats out of saved disk history, benchmark history, and Private Memory. |
| **Verified downloads** | Every catalog model and engine archive is verified against pinned SHA-256 checksums. |
| **Redacted exports** | Local deterministic scrubbing of SSNs, card numbers, emails, phone numbers, and custom terms before sharing. |
| **AppContainer Python isolation** | Windows builds execute chat Python blocks inside a zero-capability AppContainer with no network or user-file access. |

*Note: Local chat, space, memory, workflow, and benchmark SQLite databases under `BENCHLM_HOME` are unencrypted on disk; external CLIs in Projects run only with explicit approval and use their own permissions. [Full privacy &amp; security details](docs/guide/privacy.md)*

---

<a id="terminal-workspace"></a>

## Prefer the terminal?

Launch the full keyboard-driven workspace—**Chat**, **Models**, **Activity**, **Logs**, and **Connect**—or attach to a running Studio engine with `--attach`:

```powershell
.\benchlm-cli.exe terminal
```

<img src="docs/images/terminal-activity.png" alt="BenchLM Terminal Activity view showing a completed local request, GPU memory, system RAM, and response timings" width="960">

---

## For developers

Run from source on Windows, macOS, or Linux (Python 3.10+):

```powershell
git clone https://github.com/bryanbans/BenchLM.git
cd BenchLM
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\benchlm.exe run --app
```

- **[User Guide](docs/README.md)** · **[Technical Reference](docs/GUIDE.md)** · **[Projects Guide](docs/PROJECTS.md)** · **[Roadmap](docs/ROADMAP.md)**
- **[Sample Workspaces &amp; Prompts](examples/README.md)** · **[Hardware Benchmarks](docs/benchmarks/8-12-gib.md)** · **[Release Checksums](https://github.com/bryanbans/BenchLM/releases/latest)**

---

## Support BenchLM

BenchLM is free, open source (MIT), and independently built. A coffee helps fund physical hardware testing on more everyday laptops and budget GPUs.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000)](https://buymeacoffee.com/bryanbans)

**Sponsorships, hardware partnerships, and collaborations** · [Bryan Bans on GitHub](https://github.com/bryanbans) · [Bryan Bans on LinkedIn](https://www.linkedin.com/in/bryanbans/)

<p align="center">
  <strong>Private, capable AI on hardware you already own.</strong><br>
  ⭐ Star the repo if BenchLM is useful to you &nbsp;·&nbsp;
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>
