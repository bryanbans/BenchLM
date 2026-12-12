<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Your own personal, powerful AI.<br>Right on your computer.</h1>

<p align="center">
  <strong>Find a model that fits your computer. Give it real work. Check the result.</strong><br>
  BenchLM is an open-source desktop workbench for local models. No account or API key required for local inference.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/inference-local%20by%20default-2ea043" alt="Local by default">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT License"></a>
</p>

<p align="center">
  <strong><a href="https://github.com/bryanbans/BenchLM/releases/latest">Download for Windows x64</a></strong> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/GUIDE.md">User guide</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

<a id="see-it-in-action"></a>

![BenchLM Studio shows local JavaScript beside an interactive meteor photography planner. Moving the exposure slider changes how many frames fit in ten minutes.](docs/images/nightshift-demo.gif)

**How many photos can you take in ten minutes?** In Studio, a local Qwen 2.5 Coder 7B model finished the JavaScript for **Nightshift** from a supplied design and formula. At 60 seconds per exposure and 2 seconds to read out each frame, the live preview shows **9 shots**. Drag the slider to 10 seconds and you get **50**.

[Build it from the same prompt](examples/nightshift/README.md) · [Inspect the working HTML](examples/nightshift/index.html) · [Check the math in Projects](#projects)

<a id="why-benchlm"></a>
<a id="what-you-can-do"></a>

| What do you want to do? | Where to start |
| --- | --- |
| Explain a budget overrun | [Open a sample workbook, check the citation and save a brief](#document-analysis) |
| Review a code change | [Inspect the diff, queue tests and get a second opinion](#projects) |
| Use your existing coding tools | [Connect Codex CLI or Claude Code to a local model](#coding-tools) |
| Decide which model to keep | [Compare accuracy, speed and memory on the same task](#benchmarks) |

<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>

## Quick start

1. Download the **Windows x64 ZIP** from [Releases](https://github.com/bryanbans/BenchLM/releases/latest), extract it and open `BenchLM.exe`. No Python installation required.
2. Follow setup to download the engine and a recommended model. BenchLM checks catalog downloads against pinned SHA-256 hashes. Once the model is running, local chat and document analysis work offline.
3. Start in **Basic**. Choose **Chat → Sample files** to try the example below, or open **Guides** for a walkthrough. Switch to **Power** for model tuning, Git and agent controls.

**Release status** · [v0.10.0](https://github.com/bryanbans/BenchLM/releases/tag/v0.10.0) adds indexed Projects search, faster repeat document queries and reuse of a loaded model. Apple Silicon macOS and Ubuntu 24.04 amd64 are [CI-tested previews](docs/PLATFORM-VALIDATION.md). Packaged previews lack isolated Python execution.

<a id="chat-with-your-documents-completely-offline"></a>
<a id="document-analysis"></a>

## Find a $31,720 overrun and trace it to the source

Open **Sample files → Find where a construction business is losing time**. The fictional company’s [sample folder](examples/construction-ops) includes purchasing rules, job-start instructions and a cost workbook. Choose **Concise answers** and send this prompt.

> How much did crew standby exceed the Q3 budget? Show the subtraction and cite the cost summary on page 2 of the workbook.

![Basic mode opens the Ridgeway Builders sample, calculates the crew standby overrun, opens the cited sheet and pins the answer to a Working Brief.](docs/images/standby-demo.gif)

**Check the row before you share it.** An earlier attempt cited the wrong sheet. Open the citation for *Standby and Rush Breakdown* and check **Crew Standby**. Actual cost was **$34,720** against a **$3,000** budget. The larger **$42,060** overrun includes rush costs too. Pin the verified answer to the **Working Brief**, then review the brief for sensitive details before exporting.

<details>
<summary><strong>Use your own files or read a scanned PDF</strong></summary>

Create a **Private Space** for related files. Add PDFs, Word documents, spreadsheets, CSV, email, Markdown or code. A local vision model can read up to eight scanned pages per import. Check the original page alongside the extracted text.

![An earlier Studio build answers a question from a scanned PDF offline and shows the source page.](docs/images/offline-pdf-demo.gif)

[More sample workflows](examples/README.md) · [Preview context from a trusted MCP connector](docs/GUIDE.md#use-an-mcp-connector)

</details>

## Projects

**Can the camera really fit ten shots?** Open a trusted Git folder in **Power**, expand **Git diff** and insert the relevant excerpt into a thread. Local sees the text you supply and recent conversation. It does not automatically read the folder.

![Projects expands a Git diff, reviews a timing bug locally, produces a regression assertion and queues a follow-up while another thread runs.](docs/images/projects-demo.gif)

The model fixed the formula but claimed ten frames would fit. Ten would take **620 seconds**. Asking for a regression test exposed the mismatch and produced `assert exposure_budget(10, 60, 2) == 9`. [Run the check yourself](examples/nightshift/README.md#review-the-python-version).

Keep the review open while another thread drafts a QA checklist. Reorder waiting prompts, **Fork here** to explore a different fix, or **Hand off** an answer to another agent after editing it. Top-level jobs run one at a time while the server is running. After a restart, review interrupted work before choosing **Resume**.

### Choose who reviews the work

| Workflow | How it runs | When to use it |
| --- | --- | --- |
| **Single** | One lead answers once. | Get a focused review of a diff. |
| **Auto review** | A reviewer sees the task and draft. Local twice uses the same model. | Check a proposed fix for missing tests. |
| **Swarm** | Two distinct agents propose a solution and assess risks in parallel. The lead combines the two reports. | Compare approaches before editing. Three calls, no write mode. |

The demo used **Local** with Offline Lock enabled. **Codex** and **Claude Code** are optional installed CLIs. External runs require approval and Offline Lock off. They can read files, send context to providers and incur charges. Only a Codex lead in a managed Git worktree can request write access in Single or Auto review. A worktree separates edits but provides no security isolation.

[Projects guide and permissions](docs/PROJECTS.md) · [Try a two-thread workflow](docs/PROJECTS.md#try-a-two-thread-workflow)

<a id="claude-code-on-your-own-gpu"></a>
<a id="coding-tools"></a>

## Use a local model from Codex CLI or Claude Code

You can also start in your editor or terminal. The client calls BenchLM on `127.0.0.1` for inference and manages its own tools and permissions. **Monitor & Logs** shows the requests and tool calls.

![Codex CLI fixes a Python discount function and passes its unit test while BenchLM tracks local Responses API calls.](docs/images/codex-local-demo.gif)

*Selected output from a real Codex CLI run with local Qwen3 30B-A3B. This demonstrates the local API connection, separate from launching a CLI in Projects.*

<details>
<summary><strong>Configure Claude Code or Codex CLI</strong></summary>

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

[Connect Continue, Cline, Aider or an OpenAI SDK](docs/GUIDE.md#connect-coding-tools)

</details>

<a id="what-can-my-pc-run"></a>
<a id="models"></a>
<a id="benchmarks"></a>

## Which model earns its place on your PC?

**What changed in 0.10.0?** On one PC, opening a 500-thread sample workspace transferred **79 KB** of initial state, down from **10.4 MB**. A repeat search across 1,000 sample pages took **8.5 ms**, down from **76.8 ms**. Building the index added **15 ms** to the first query. [See the measurements and reproduce them](docs/benchmarks/workspace-0.10.md).

Open **Guides → Run a benchmark**. Give two installed models the same invoice, then compare the fields they got right, elapsed time and peak GPU memory when available.

![Two local models pass the same invoice checks with different runtimes and memory use.](docs/images/guided-benchmark-demo.gif)

**Turn your own task into a benchmark.** Choose **Make a benchmark** in Chat. Specify the values a document answer must contain or the Python assertions a solution must pass. BenchLM withholds those answers during inference. [Try a ready-made camera timing bug and three checks](examples/nightshift/README.md#benchmark-a-fix).

### Speed and correctness can point to different models

In this [published coding run](docs/benchmarks/8-12-gib.md), the smaller model generated code more than three times as fast. Only the larger model passed the multi-file task with BenchLM’s placement settings.

| Model | VRAM target | Peak VRAM | Decode | Coding | Multi-file | Tools |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| Qwen 2.5 Coder 7B | 8 GiB | 7.40 GiB | 140.7 tok/s | 1/3 | Fail | 1/2 |
| Qwen 3 30B-A3B | 12 GiB | 9.92 GiB | 42.8 tok/s | 2/3 | Pass | 1/2 |

Both runs used **one RTX 5070 Ti** on Windows 11 with 64 GB RAM. The targets are memory budgets on that card. The small task set illustrates a tradeoff on one system. [See the full results, including llama.cpp wins](docs/benchmarks/8-12-gib.md) or [look up tested configurations](docs/GUIDE.md#look-up-tested-configurations).

<details>
<summary><strong>Bring your own GGUF or tune for limited memory</strong></summary>

Start with **Quality**. Compare **Balanced** and **Max Speed** on your own case if you need more room. Reserve GPU memory for other apps and check actual usage during the run. For a vision GGUF, check that the matching projector is present before trying a scan.

![BenchLM detects a missing projector and enables image input after the companion file is supplied.](docs/images/gguf-projector-demo.gif)

[Open a GGUF](docs/GUIDE.md#open-your-own-gguf) · [Compare performance profiles](docs/GUIDE.md#performance-profiles) · [Run multi-task coding evaluations](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2)

</details>

<a id="smart-secure-safe"></a>

## What stays on your computer?

| Control | Scope |
| --- | --- |
| **Local inference** | The model runs on your computer. Setup and new downloads need connectivity. You can work offline with installed models. |
| **Offline Lock** | Blocks non-loopback connections in BenchLM’s Python process and new external Projects runs. It cannot firewall other programs, including clients, connectors and child processes. |
| **Private mode** | Avoids saving chat history. Projects is unavailable in this mode. Ordinary Projects history includes prompts, replies and folder paths in an unencrypted SQLite database under `BENCHLM_HOME`. [Read the migration and retention notes](docs/PROJECTS.md#storage-and-upgrades). |
| **Redacted export** | Masks common sensitive patterns. Review the exported text before sharing it. |
| **Python isolation** | The Windows package runs generated Python in an AppContainer. External coding tools use their own permissions. |

*The Nightshift, Projects and workbook demos show selected moments from v0.9.1 using local Qwen 2.5 Coder 7B. Other captures show earlier builds. Waiting times are shortened. Model outputs vary.*

## Terminal workspace

Run BenchLM entirely in your terminal. Use **Chat**, **Models**, **Activity**, **Logs**, and **Connect** to start a local model, stream replies, and watch what the engine is doing.

```powershell
.\benchlm-cli.exe terminal
```

If you installed the Python package, use `benchlm terminal`. Press **Tab** to switch views. In **Models**, press **Enter** to take the suggested setup step. Add `--attach` to chat with or monitor a server that’s already running. [Terminal guide](docs/GUIDE.md#terminal-workspace)

<img src="docs/images/terminal-activity.png" alt="BenchLM Terminal Activity view showing a completed local request, GPU memory, system RAM, and response timings" width="960">

---

## For developers

The Windows ZIP includes `benchlm-cli.exe`. To run from source on Windows, use Python 3.10 or newer.

```powershell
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
