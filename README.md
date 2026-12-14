<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Get the best local AI performance<br>from the PC you already own.</h1>

<p align="center">
  <strong>Choose a model that fits. Measure it locally. See what tuning changes.</strong><br>
  Built for CPU-only laptops, integrated graphics and 4–8 GB gaming GPUs, with room to scale up.<br>
  Free and open source. Local inference needs no account, API key or subscription.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/inference-local%20by%20default-2ea043" alt="Local by default">
  <a href="#coding-tools"><img src="https://img.shields.io/badge/APIs-OpenAI%20%2B%20Anthropic-267973" alt="OpenAI and Anthropic compatible APIs"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT License"></a>
</p>

<p align="center">
  <strong><a href="https://github.com/bryanbans/BenchLM/releases/latest">Download for Windows x64</a></strong> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#what-benchlm-does">Features</a> ·
  <a href="#benchmark-your-own-pc">Benchmark your PC</a> ·
  <a href="docs/README.md">User guide</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

<a id="see-it-in-action"></a>

![Optimize My PC compares coding speed, delay and correctness across three settings for one installed model.](docs/images/optimize-my-pc.png)

**What would you run?** On this RTX 5070 Ti, the 8,192-token setting passed both coding checks at 151.5 tokens/s. The 2,048-token setting passed one at 141.6 tokens/s. Cache precision and CPU threads also changed. [Run the comparison on your own hardware](#compare-a-tuning-preset-with-your-baseline).

<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>

## Quick start

1. [Download BenchLM 0.16.0 for Windows x64](https://github.com/bryanbans/BenchLM/releases/download/v0.16.0/BenchLM-0.16.0-windows-x64.zip), extract the ZIP and open `BenchLM.exe`. No Python installation required. [Verify the checksum](docs/guide/start.md).
2. Follow the [Setup wizard](docs/guide/start.md#setup-wizard) to check your hardware, install the engine, choose a model and test a reply. On a basic laptop, try **Qwen 2.5 Coder 1.5B** first. BenchLM verifies catalog downloads against pinned SHA-256 hashes.
3. Choose **Save and benchmark** for an eligible text model. Run a **Quick** baseline, open **Optimize My PC** and compare settings. Select **Compare with baseline** on a passing preset to retest it.

Both tools are available in **Basic** and **Power**. Reopen **Setup wizard** from the sidebar whenever you want to change your setup. Once the engine and model are installed, you can work offline.

**[Release notes and Python packages](https://github.com/bryanbans/BenchLM/releases/tag/v0.16.0)** · [User guide](docs/README.md) · [Troubleshooting](docs/guide/help.md) · [Apple Silicon and Ubuntu previews](docs/PLATFORM-VALIDATION.md). Packaged previews lack isolated Python execution.

<a id="why-benchlm"></a>
<a id="what-you-can-do"></a>

## What BenchLM does

| Start with a goal | What you can do |
| --- | --- |
| **[Benchmark My PC](#benchmark-your-own-pc)** | Check speed, first-token delay, memory pressure and accuracy. Repeat for one or five minutes to detect slowdowns. |
| **[Optimize My PC](#compare-a-tuning-preset-with-your-baseline)** | Compare cache precision, thread counts and context sizes. Retest a preset or [restore a passing setup](#track-performance-across-sessions). |
| **[Work with evidence](#evidence-based-answers)** | Choose General, Grounded, Strict or Research. Review the passages supplied to the model. |
| **[Automate local reports](#automated-ai-workflows)** | Schedule a workflow with approval and resource controls. |
| **[Manage local context](#living-knowledge-base)** | Search synchronized files and control [private memory](#private-memory). |
| **[Route each question](#model-routing)** | Let BenchLM select an installed model for chat, code, or scans. See why it chose that model or take control manually. |
| **[Find a model that fits](#model-fit)** | Check GPU memory, system RAM, and disk space. See how BenchLM plans to run a model before you download it. |
| **[Check a claim](#document-analysis)** | Ask about files in a Private Space, open a cited page, and pin verified findings to a Working Brief. |
| **[Build and test software](#build-and-test)** | Try an interactive web app beside the chat or run Python in the Windows sandbox. |
| **[Coordinate agents](#projects)** | Review a Git diff, queue follow-ups, or have two agents assess a change in parallel. External agents require approval. |
| **[Use your coding tools](#coding-tools)** | Connect Codex CLI, Claude Code, Continue, Cline, or Aider to a model running on your computer. |
| **[Compare local models](#benchmarks)** | Score two models on the same document question or Python task. Compare correctness, time, and available memory metrics. |
| **[Work offline](#smart-secure-safe)** | Use installed models without a connection. Choose Private mode when you want to skip saving chat history. |
| **[Stay in the terminal](#terminal-workspace)** | Start a model, stream replies, and inspect live activity and logs from the command line. |

## Benchmark your own PC

In Studio, choose **Benchmark My PC** in the sidebar, select an installed text model and press **Run baseline**. If no eligible model is installed, open the setup guide from that screen. Starting a run unloads the active model. Close other heavy apps for more consistent results.

### Test sustained performance

Choose a **Test length** before starting a baseline or preset retest.

| Mode | Workload | When to use it |
|---|---|---|
| Quick (default) | Nine short replies | Compare settings quickly or prepare a community submission |
| Sustained, 1 minute | Continuous short replies | Check whether response times change under load |
| Sustained, 5 minutes | The same workload for longer | Check a promising configuration on a laptop or a slower PC |

Keep power mode and background apps consistent. File verification, engine startup and the initial two checks happen before the timer. BenchLM repeats one deterministic prompt with prompt caching disabled and up to 80 generated tokens per reply. It finishes the last reply and repeats both checks after the timer. A check counts only if it passes both times. Stopping a test preserves earlier results.

The report divides the timed interval into thirds. Replies count toward the third in which they started. Each column shows median speed, first-token delay and sampled system memory use. A missing measurement appears as **N/A**. Studio needs at least three replies in both the early and late windows to judge speed changes. It flags a speed drop of at least 20%, an increase in first-token time of at least 25% and 100 ms, or a rise of at least 0.5 GiB in median RAM or VRAM use. These are signals to repeat the test. They cannot establish overheating, a memory leak or stability on long documents.

For a local command-line report, use an installed chat-capable catalog model and choose 60 or 300 seconds. In PowerShell from the extracted Windows folder, replace `benchlm` with `.\benchlm-cli.exe` in these commands.

```sh
benchlm bench-hardware qwen2.5-coder-1.5b --duration 60 --export sustained.json
```

### Track performance across sessions

Open **Benchmark My PC / Benchmark history** to compare saved Studio runs. Choose a model to filter recent runs. Select a run to see its nearest earlier match or choose another reference of the same test length, including a different model. When three or more runs match, select a bar under **Speed over time** to change the reference.

![Benchmark history compares quick runs across two BenchLM builds, with separate timings, memory readings and checks.](docs/images/benchmark-history.png)

Studio flags a possible regression when a newer matching run loses at least 10% generation speed or passes fewer chat checks. Compare the BenchLM and engine versions, then repeat under similar load before attributing a change to an update.

**Start selected settings** launches the model with the saved context, cache, threads and memory reserve for this session. Both checks must have passed. Studio checks the hardware, model and engine file identities and current placement first. Benchmark again after an engine or hardware change.

Studio retains the latest 100 completed baseline and preset benchmark summaries in an unencrypted local database (`benchmark-history.sqlite3` in the BenchLM data folder). This includes timestamps, model IDs, settings, versions, file and hardware fingerprints and measurements. Prompts, replies and file paths are excluded. Private Session skips history recording and access. The separate JSON export remains optional.

### Understand the results

Studio highlights one finding first. Expand additional findings for other possible limits. Follow the suggested action to compare settings, browse chat models from smallest to largest or review engine setup. BenchLM never changes settings or installs a model based on a warning.

- **Memory** guidance appears at 90% system RAM use or 95% dedicated VRAM use. Both peaks include other apps. The VRAM rule requires one dedicated CUDA GPU because the sampler totals NVIDIA usage across devices. Shared graphics use system RAM.
- **Responsiveness** guidance appears below 5 tokens per second or at a median first-token delay of one second or more. Quick tests flag a speed drop of at least 20% from the first three replies to the last three. All modes flag a drop of at least 10% against a matching reference.
- **Accuracy** guidance identifies missed checks. An answer with extra wording can fail exact matching even when the underlying answer is correct.

These thresholds are starting points for investigation. Repeat the test under similar conditions before drawing conclusions. Guidance stays local and is excluded from the JSON report.

### Compare a tuning preset with your baseline

1. Review the baseline speed, first-token latency, startup time, memory peaks and two chat checks. Use **Save or share results** on a quick baseline for an optional community submission.
2. Choose **Optimize My PC**. Studio carries your model selection over. Run a chat or coding comparison, choose a saved winner and select **Compare with baseline**.
3. Press **Retest** for that preset. Studio temporarily uses its context, cache, thread count and memory reserve. Both runs use identical short chat tasks, even for a preset selected by coding tests. These results cannot establish coding quality or long-context performance.
4. Review the changes side by side. Higher decode speed and more checks passed are desirable. Lower response times and memory use can help on constrained PCs. Use **Save both results** for a local JSON copy. To keep using the preset, start it from **Optimize My PC**.

The live retest screen pairs runs within the current session. Benchmark history keeps summaries across sessions. Each test length has its own baseline. Repeated retests use the same baseline. **New baseline** replaces it after a successful run. If you start from a saved preset without a baseline, Studio guides you through the baseline first.

For the baseline test from the command line, install the engine and a pinned text model in Setup, then run

```sh
benchlm bench-hardware qwen2.5-coder-1.5b --export result.json
```

Substitute your installed chat-capable catalog ID. BenchLM verifies the file, runs two exact-answer checks and times nine short replies at 2,048 context with f16 cache by default. Compare the first and last three median decode rates for early slowdowns. These short runs cannot establish long-term thermal stability. Peak memory includes other apps. Missing RAM and VRAM readings appear as `null`.

The command creates a new file without uploading it. Review the OS family, core count, memory, model, placement, settings, check outcomes and timings before [submitting a public hardware report](https://github.com/bryanbans/BenchLM/issues/new?template=hardware-benchmark.yml). Add CPU and GPU models manually. The export omits device names, paths, prompts and replies. Hardware Lookup keeps these short chat measurements separate from its matched comparison dataset.

<a id="model-fit"></a>

## What can your computer run?

Start with **Models** to see recommendations for your machine. A model needs room for both its weights and the conversation. If you work with long reports, compare context length and available memory before choosing a larger model.

| For this task | Examples from the catalog |
| --- | --- |
| Short replies on a CPU-only laptop | Qwen 2.5 Coder 1.5B or 3B |
| Writing and reviewing code | Qwen 2.5 Coder 3B, 7B or 32B |
| Reading scans, charts, and screenshots | Qwen 2.5 VL 3B, 7B or Gemma 3 12B Vision |
| Reasoning through a problem | DeepSeek-R1 Distill Qwen 14B or Qwen 3 30B-A3B |

Already have a model? [Open a compatible GGUF](docs/GUIDE.md#open-your-own-gguf) to check its memory requirements and whether it needs a companion file for images. [Look up tested configurations](docs/GUIDE.md#look-up-tested-configurations).

## Evidence-based answers

Choose how Chat uses your files from the menu beside **Memory**.

- **General** gives everyday assistance.
- **Grounded** prioritizes documents and asks the model to label outside knowledge.
- **Strict** returns only selected passages copied from retrieved text with page links, or declines.
- **Research** compares accounts and flags contradictions, missing details and next checks.

Try asking who owns a deadline in Strict, then switch to Research to compare conflicting dates. Open the cited pages to check the wording. Models can select irrelevant passages or draw incorrect conclusions. [Read the evidence guide](docs/guide/evidence.md).

![Strict mode shows two sign-off dates with links to the original pages](docs/images/evidence-strict.png)

## Automated AI workflows

**Every Friday, review project commitments, compare progress with last week and draft an executive summary.** Start with the built-in Friday review or create a daily risk briefing, decision digest or custom report.

1. Open **Workflows**, choose a Private Space and optionally include its linked folder. Set the schedule and model.
2. Select **Dry run** to check the passages and comparison baseline without starting a model. Review each run by default or explicitly allow automatic generation.
3. Set limits on passages, output tokens, runtime and history. Open a completed report to inspect citations, check document changes and export Markdown.

![Studio Workflows showing a scheduled review and local execution history](docs/images/workflows-review.png)

Keep Studio running for scheduled work. Missed runs return for review. Reports use a bounded sample of the documents and remain in unencrypted local history. [Try a two-run project review and check its sources](docs/guide/workflows.md).

## Living knowledge base

Turn a business folder into a searchable Private Space. Search for an exact invoice ID or ask “How much vacation can I take?” to find a policy that says “paid annual leave.”

1. Create a **Private Space**, choose **Link folder**, then **Link folder and sync**. BenchLM checks subfolders while running and incrementally updates its local index.
2. Search immediately by keyword. For paraphrases, install the local engine, choose **Download · 84 MB**, then **Enable**. The embedding model runs locally on CPU.
3. Ask in Chat and open a citation to check the relative path, page and passage. **Pause** stops sync and folder search. **Disconnect** removes the index and keeps your originals.

[Walk through a folder sync](docs/guide/files.md#living-knowledge-base) · [See the 2,003-file retrieval check](docs/benchmarks/knowledge.md)

Folder indexes contain unencrypted text. Search quality depends on the documents and model. Check sources before relying on an answer.

## Private memory

Keep preferences, workspace conventions and project decisions on this computer. BenchLM never mines your conversations for notes. Every note starts in review, and **you choose when to use it**.

1. Open **Memory → + New note** above the message box. Try “Use UTC for observation times and show elevations in degrees.” Choose a lifetime and **Save for review**.
2. Choose **Approve → Use once → Done**. Ask your installed model to plan a meteor watch. Expand **Memory** on your message to check which notes you selected.
3. Start a **Private Session** from the privacy menu for a temporary chat without memory or saved chat history.

![Memory showing one note in review and one selected for the next message](docs/images/memory-review.png)

Personal notes stay in ordinary chats. Each Private Space has separate workspace notes. Each project has its own decisions for single-agent local tasks. The local database is unencrypted and replies may repeat details in history. [Walk through scopes, retention, and deletion](docs/guide/privacy.md#private-memory).

<a id="model-routing"></a>

## Hardware-aware intelligent routing

**Keep working in one chat as the task changes.** Leave **Model → Automatic** selected beside the message box in Basic or Power. Here’s what happened on our test PC with three models installed.

| What we asked | What BenchLM chose | Why |
| --- | --- | --- |
| “What is the capital of Japan?” | Qwen 2.5 Coder 7B | A lightweight model could handle the short question. |
| A follow-up Python coding task | Qwen 3 30B-A3B | It passed **2 of 3** local coding tests. The faster 7B model passed **1 of 3**. [Compare the benchmark results](#benchmarks). |
| “When do doors open?” with a scanned event flyer | Qwen 2.5 VL 7B | The PDF had no selectable text. The vision model read the scan and answered **8:15 PM** with a page citation. |

**Working with limited GPU memory?** BenchLM checks free VRAM and system RAM against the space needed for the model and conversation. It can adjust cache precision or split work between GPU and CPU. Expand the model name above the prompt to inspect the memory plan and see which measurements informed the choice.

### Choose how BenchLM routes a request

| Mode | How it chooses |
| --- | --- |
| **Automatic** | Favors lightweight everyday answers, local coding results for code, and a vision model with its projector for scans. |
| **Fastest** | Prioritizes memory fit and measured generation speed. Falls back to estimates when calibration is missing. |
| **Highest Quality** | Favors coding evidence, context capacity, model size, and cache precision. Larger models can take longer to load. |
| **Manual** | Keeps the model you choose in the header. Select a vision model yourself for scans. |

Switching models takes time. The router only uses installed models. Projects, benchmarks, and connected clients keep their existing controls. [How routing works and how to calibrate it](docs/GUIDE.md#model-routing).

<a id="chat-with-your-documents-completely-offline"></a>
<a id="document-analysis"></a>

## Ask your files a question and check the source

Create a **Private Space** for PDFs, Word documents, spreadsheets, CSV, email, Markdown, or code. Use **Personal tutor** to study your notes one question at a time, or **Spot gaps & build checklist** to compare procedures against what happened on a job.

### Trace a $31,720 overrun to the workbook

Open **Sample files → Find where a construction business is losing time**. The fictional company’s [sample folder](examples/construction-ops) includes purchasing rules, job-start instructions and a cost workbook. Choose **Concise answers** and send this prompt.

> How much did crew standby exceed the Q3 budget? Show the subtraction and cite the cost summary on page 2 of the workbook.

![Basic mode opens the Ridgeway Builders sample, calculates the crew standby overrun, opens the cited sheet and pins the answer to a Working Brief.](docs/images/standby-demo.gif)

**Check the row before you share it.** An earlier attempt cited the wrong sheet. Open the citation for *Standby and Rush Breakdown* and check **Crew Standby**. Actual cost was **$34,720** against a **$3,000** budget. The larger **$42,060** overrun includes rush costs too. Pin the verified answer to the **Working Brief**, then review the brief for sensitive details before exporting.

<details>
<summary><strong>Read a scanned PDF offline</strong></summary>

A local vision model can read up to eight scanned pages per import. Check names, numbers, and tables against the original page. [Set up local scanning](docs/GUIDE.md#read-a-scanned-pdf-locally).

![An earlier Studio build answers a question from a scanned PDF offline and shows the source page.](docs/images/offline-pdf-demo.gif)

[More sample workflows](examples/README.md) · [Preview context from a trusted MCP connector](docs/GUIDE.md#use-an-mcp-connector)

</details>

<a id="build-and-test"></a>

## Build an app and test the code

![BenchLM Studio shows local JavaScript beside an interactive meteor photography planner. Moving the exposure slider changes how many frames fit in ten minutes.](docs/images/nightshift-demo.gif)

**Nightshift · How many photos fit in ten minutes?** Given a starter design and formula, Qwen 2.5 Coder 7B finished the JavaScript locally. In the live preview, shortening the exposure from 60 seconds to 10 increases the count from **9 shots to 50**.

[Try the same prompt](examples/nightshift/README.md) · [Inspect the working HTML](examples/nightshift/index.html) · [Check the math in Projects](#projects)

**Preview it in Chat.** Ask for a self-contained HTML page with CSS and JavaScript, then choose **Preview**. Try the controls beside the generated code. For [Nightshift](examples/nightshift/README.md), move the slider to 30 seconds. With two seconds of readout per shot, the planner should show **18 complete frames**.

**Run a Python check.** On Windows, ask for a Python function and its tests in one code block. Review the code, then choose **Run in Sandbox**. BenchLM runs it in a Windows AppContainer with network and user-file access restricted. [Check sandbox isolation](docs/GUIDE.md#check-the-code-sandbox).

**Get a second opinion.** If you have another local model installed, choose **Second opinion** to compare replies side by side. When the answers disagree, turn the disputed claim into a [repeatable test](#benchmarks).

<a id="projects"></a>

## Review code with a team of agents

**Can the camera really fit ten shots?** Open **Projects** in **Power** mode, choose a trusted Git folder, expand **Git diff** and insert the relevant excerpt into a thread. Local sees the text you supply and recent conversation. It does not automatically read the folder.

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

Keep your editor or terminal workflow. BenchLM serves OpenAI-compatible **Responses** and **Chat Completions** endpoints plus an Anthropic-compatible **Messages** endpoint on `127.0.0.1`. Your client manages its own tools and permissions. See requests and tool calls in **Monitor & Logs**.

Open **Guides → Connect a coding tool** to test the connection, or use the settings below. [Setup for Continue, Cline, Aider, and OpenAI SDKs](docs/GUIDE.md#connect-coding-tools).

![Codex CLI fixes a Python discount function and passes its unit test while BenchLM tracks local Responses API calls.](docs/images/codex-local-demo.gif)

*Selected output from a real Codex CLI run with local Qwen3 30B-A3B. This demonstrates the local API connection, separate from launching a CLI in Projects.*

<details>
<summary><strong>Connect Claude Code from PowerShell</strong></summary>

<a id="claude-code"></a>

Use BenchLM's Anthropic-compatible Messages API. With Qwen2.5 Coder 7B running, launch Claude Code from PowerShell.

```powershell
$env:ANTHROPIC_BASE_URL = "http://127.0.0.1:4141"
$env:ANTHROPIC_AUTH_TOKEN = "benchlm-local"
claude --model qwen2.5-coder-7b
```

If you set an API key in BenchLM, use it in place of `benchlm-local`. [Anthropic tool-call benchmark](docs/benchmarks/8-12-gib.md#tool-call-follow-up-in-v081)

</details>

<details>
<summary><strong>Configure Codex CLI</strong></summary>

<a id="codex-cli"></a>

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

</details>

<a id="what-can-my-pc-run"></a>
<a id="models"></a>
<a id="benchmarks"></a>

## Which model earns its place on your PC?

Open **Optimize My PC** in either Basic or Power. Install the local engine and at least one model, choose Everyday chat or Coding, then run the comparison. BenchLM unloads the active model, tests up to two installed models and leaves the engine idle until you choose a preset. Finish active tasks before starting.

Each trial checks two short answers and measures three replies. Compare median generation speed, first-token delay, startup and sampled system memory. **Fastest** favors throughput, **Balanced** favors interactive response time with room for context, and **Best Quality** favors context and precision among passing configurations. These are short probes. Check important work with your own tasks.

The last successful comparison for each workload stays on this PC. Studio setup and `benchlm-cli recommend --workload coding` use matching results when available. Quality selects Best Quality, Balanced selects Balanced, and Max Speed selects Fastest. The reported speed is the median from that workload. If the files, hardware or placement change, or you specify a cache override, BenchLM returns to an estimated fit.

Starting a preset applies it to the current session. BenchLM recalculates layer placement against available memory. Rerun after changing the engine, model or hardware.

Open **Guides → Run a benchmark**. Give two installed models the same invoice, then compare the fields they got right, elapsed time and peak GPU memory when available.

![Two local models pass the same invoice checks with different runtimes and memory use.](docs/images/guided-benchmark-demo.gif)

**Turn your own task into a benchmark.** In **Power**, choose **Make a benchmark** in Chat. Specify the values a document answer must contain or the Python assertions a solution must pass. BenchLM withholds those answers during inference. [Try a ready-made camera timing bug and three checks](examples/nightshift/README.md#benchmark-a-fix).

**Put the results to work.** [Automatic routing](#model-routing) can use your local coding scores to choose a model for the next programming task. **Fastest** uses separate speed calibration data when available.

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

### Workspace performance in v0.10.0

On one PC, opening a 500-thread sample workspace transferred **79 KB** of initial state, down from **10.4 MB**. A repeat search across 1,000 sample pages took **8.5 ms**, down from **76.8 ms**. Building the index added **15 ms** to the first query. [See the measurements and reproduce them](docs/benchmarks/workspace-0.10.md).

<a id="smart-secure-safe"></a>

## What stays on your computer?

After setup, you can disconnect and work with installed models. If you approve an external agent in Projects, its CLI can read files, send context to its provider, and incur charges.

| Control | Scope |
| --- | --- |
| **Local inference** | The model runs on your computer. Setup and new downloads need connectivity. Local chat and file analysis work offline after setup. |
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
