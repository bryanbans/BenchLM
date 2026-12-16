<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Your PC can already run its own AI.</h1>

<p align="center">
  BenchLM checks your computer, picks a model that fits, and sets it up in a few clicks.<br>
  Then chat, ask about your files, or get help with code, even offline.<br>
  <strong>For power users:</strong> measured benchmarks, precision tuning, and a local API for Claude Code and Codex CLI.<br>
  <strong>Free. No account. No subscription. Secure on your own hardware.</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/inference-100%25%20local%20%26%20offline-2ea043" alt="100% local and offline">
  <a href="#coding-tools"><img src="https://img.shields.io/badge/APIs-OpenAI%20%2B%20Anthropic-267973" alt="OpenAI and Anthropic compatible APIs"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT License"></a>
</p>

<p align="center">
  <strong><a href="https://github.com/bryanbans/BenchLM/releases/latest">Download for Windows x64</a></strong> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#why-benchlm">Why BenchLM</a> ·
  <a href="#model-fit">What can I run?</a> ·
  <a href="#coding-tools">Claude Code &amp; Codex CLI</a> ·
  <a href="docs/README.md">User Guide</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

<a id="see-it-in-action"></a>

![Optimize My PC compares local model settings, generation speed, first-token delay, and short accuracy checks.](docs/images/optimize-my-pc.png)

<p align="center">
  <em>Optimize My PC shows how quickly replies start and how much memory each setup uses.<br>
  This PC has an RTX 5070 Ti. Yours can run a small model on the CPU if it has enough memory.</em>
</p>

| New to local AI? | Already run models? |
| --- | --- |
| Download, open, and let the Setup wizard pick a model for you. Your first reply arrives in minutes. | Benchmark against your baseline, tune placement and cache, then serve the model to Claude Code, Codex CLI, or your editor. |
| [Get started&nbsp;→](#quick-start) | [Benchmarks and tuning&nbsp;→](#benchmarks) |

---

<a id="why-benchlm"></a>
<a id="what-benchlm-does"></a>
<a id="what-you-can-do"></a>

## Why BenchLM?

**llama.cpp runs the model. BenchLM helps you choose one and put it to work on Windows.** The setup wizard checks available memory and suggests a model for your task before you download it. Many PCs can run a small model on the CPU. A dedicated GPU can speed up replies.

**Try it with the [sample files](examples/README.md).** Open **Chat → Sample files**, choose the construction documents and ask *“Why do crews arrive at 6:30 without materials? Show me the purchasing rule that would prevent it.”* Follow the citations back to the original files. Once the engine and model are installed, you can do this offline without a BenchLM account.

| What would you like to do? | Try this in BenchLM |
| --- | --- |
| **[See what your PC can run](#model-fit)** | Open the Setup wizard and choose Everyday chat. Check the suggested model’s size and memory needs. |
| **[Find an answer in a file](#document-analysis)** | Ask which expense went over budget in a sample workbook. Open the citation to check the numbers yourself. |
| **[Get quicker replies](#benchmarks)** | Compare how long you wait for the first words and how fast the rest of the answer appears. Save the settings you prefer. |
| **[Try a coding idea](#build-and-test)** | Preview a small web app or run Python in an isolated Windows environment. |
| **[Use your coding tools](#coding-tools)** | Connect Claude Code, Codex CLI or an editor to a model running on your PC through the local API. |

[How local privacy works](#smart-secure-safe) · [Explore the demos](examples/README.md)

---

<a id="quick-start"></a>
<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>

## Get your first local reply

**Windows x64** is the standalone release. The 0.23.0 executables are unsigned, so Windows may show a publisher warning. [Check the ZIP against the published SHA-256](docs/guide/start.md#verify-the-windows-download) before opening it.

1. **[Download BenchLM 0.23.0 for Windows x64](https://github.com/bryanbans/BenchLM/releases/download/v0.23.0/BenchLM-0.23.0-windows-x64.zip)**. Extract the entire ZIP and open `BenchLM.exe`. Python is included.
2. **Choose a task in the Setup wizard.** Pick Everyday chat, Coding, or Images. Review the suggested model and download size, then install the engine and model. Already have a GGUF? [Open a compatible local file](docs/GUIDE.md#open-your-own-gguf).
3. **Try a question.** Choose **Save and open chat** and ask, “I have eggs, rice, and frozen peas. What can I make in 15 minutes?” Then add, “I only have one pan.” See how the answer changes as you add details.

Initial downloads need an internet connection. Once the engine and model are installed, you can disconnect and keep working. Reopen **Setup wizard** from the sidebar anytime.

[Installation guide](docs/guide/start.md) · [Release notes and Python packages](https://github.com/bryanbans/BenchLM/releases/tag/v0.23.0)

---

<a id="benchmark-your-own-pc"></a>
<a id="compare-a-tuning-preset-with-your-baseline"></a>
<a id="track-performance-across-sessions"></a>
<a id="benchmarks"></a>
<a id="what-can-my-pc-run"></a>
<a id="models"></a>

## 1. Find the settings worth keeping

**Start with a question you care about.** A quick reply is useful if it solves your problem. Try the same task with two settings and see which answer you would use.

**Measure your starting point.** Open **Benchmark My PC** and run **Quick**. It times nine replies and checks two short answers. *Time to first token* tells you how long you wait for a reply to start. *Tokens per second* tells you how fast it continues. Tokens are pieces of text, sometimes just part of a word.

**Compare settings.** Open **Optimize My PC**. Choose **Fastest** for quicker generation, **Context & Precision** to favor room for longer conversations and more precise storage of earlier text, or **Balanced** for a mix. A score of **2 of 2** means the model answered both sample questions correctly. To check how well it handles your own work, use **Make a benchmark** in Power with a document question or a Python bug.

**See if it lasts.** Run a one- or five-minute test. Compare the beginning, middle and end, then use **Benchmark history** to revisit up to 100 local runs or [restore a verified preset](docs/guide/models.md#compare-placement-and-restore-a-preset).

### Does BenchLM beat llama.cpp auto-fit?

**Neither setup won on our test PC.** We ran the same Qwen2.5 Coder 7B file through the same llama.cpp build, changing only the placement policy. The faster median switched sides between chat and coding. Both setups missed the same checks, so the benchmark withheld a winner.

![Five launches per setup on an RTX 5070 Ti. Both passed 9 of 10 chat checks and 9 of 15 coding checks.](docs/images/placement-023.png)

[Reproduce the comparison and inspect all 20 launches](docs/benchmarks/placement-023.md) · [Compare your own preset](docs/GUIDE.md#local-placement-screening) · [Test independently tuned native settings](docs/GUIDE.md#independently-tuned-native-comparisons)

**Can you help test another PC?** These measurements come from one Windows 11 desktop. A [reviewed, redacted Quick result](docs/guide/models.md#share-a-physical-pc-result) from a CPU-only laptop, integrated GPU, AMD card or 4–8 GB GPU would help fill the biggest gap in our coverage.

**Budget for text and images.** Open **Settings → Plan context for a task** to preview the local model, count retrieved passages and estimate image costs. [Try the planner](docs/GUIDE.md#plan-for-a-specific-request) or [see what changes at 8K and 16K](docs/ROADMAP-EVIDENCE.md#windows-context-screen).

**Recover a working launch.** After a startup failure, BenchLM can [restore a previously working model](docs/guide/help.md#setup-and-launch) after checking its files, runtime and available memory.

![Benchmark history compares quick runs across builds with separate timings, memory readings, and checks.](docs/images/benchmark-history.png)

<a id="coding-results"></a>

### When the faster model misses a task

In this [published coding comparison](docs/benchmarks/8-12-gib.md), the smaller model generated code faster. The larger one completed a refactor without breaking the code that called it.

| Model with BenchLM placement | VRAM budget | Peak VRAM | Generation speed | Coding tasks passed | Multi-file refactor |
| --- | ---: | ---: | ---: | ---: | --- |
| Qwen 2.5 Coder 7B | 8 GiB | 7.40 GiB | **140.7 tokens/s** | 1/3 | Missed |
| Qwen 3 30B-A3B | 12 GiB | 9.92 GiB | 42.8 tokens/s | **2/3** | **Passed** |

Placement mattered, too. In the same comparison, the **7B passed the multi-file task with llama.cpp auto-fit**. That's a good reason to try another configuration before downloading a bigger model.

These were single runs with software VRAM budgets on one 16 GiB RTX 5070 Ti and 64 GB of RAM. Both used Q4_K_M weights and FP16 cache. [Compare all four runs and inspect the raw results](docs/benchmarks/8-12-gib.md).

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

## 2. Switch models without leaving the conversation

Start with a quick question, follow up with a coding problem, then attach a scan. **Model → Automatic** can switch between installed models in the same conversation. Open the model badge to see why it switched.

| Example request | What can change |
| --- | --- |
| “What is the capital of Japan?” | A small text model can handle a short reply. |
| “Fix this Python function and write a regression test.” | A model with stronger local coding scores may take over if memory allows. |
| “When do doors open?” with a scanned flyer | An installed vision model and its matching projector can read the image. |

Choose **Automatic**, **Fastest**, **Highest Quality**, or **Manual** beside the message box. Manual keeps you in control of the model choice. [How routing works](docs/GUIDE.md#model-routing)

---

<a id="chat-with-your-documents-completely-offline"></a>
<a id="document-analysis"></a>
<a id="evidence-based-answers"></a>
<a id="living-knowledge-base"></a>
<a id="private-memory"></a>
<a id="automated-ai-workflows"></a>

## 3. Follow an answer back to the source

Try this with fictional records before opening your own. In **Chat → Sample files**, choose **Find where a construction business is losing time**. When the workbook appears, try this question.

> How much did crew standby exceed the Q3 budget? Show the subtraction and cite the cost summary on page 2 of the workbook.

Open the citation and check **Standby and Rush Breakdown**. Standby cost `$34,720` against a `$3,000` budget. The difference is **`$31,720`**. If the model says `$42,060`, it included rush orders too.

![Basic mode opens the Ridgeway Builders sample, calculates the crew standby overrun, opens the cited sheet and pins the answer to a Working Brief.](docs/images/standby-demo.gif)

Save the verified finding to a **Working Brief**. For a recurring review, create a **Private Space** with the workbook, PDFs, Word documents, CSVs, or emails.

- [Check the evidence](docs/guide/evidence.md) with **Strict** for direct quotations or **Research** to spot disagreements between files.
- [Link a local folder](docs/guide/files.md#living-knowledge-base) to sync changes and search by keyword or meaning. A local vision model can also read scanned pages. [See the 2,003-file retrieval test](docs/benchmarks/knowledge.md).
- [Approve a memory](docs/guide/privacy.md#private-memory) to reuse a preference or project decision in a future conversation.
- [Schedule a Friday review](docs/guide/workflows.md) to draft a report, highlight changes, and export the result as Markdown.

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

## 4. Build a tiny app and put it to the test

**How many 30-second exposures fit into ten minutes?** Try the [Nightshift camera planner](examples/nightshift/README.md). Each frame needs two extra seconds to read out, so the answer is **18 complete frames**. Move the slider in the live preview, then ask a second model to check the calculation.

![BenchLM Studio shows local JavaScript beside an interactive meteor photography planner. Moving the exposure slider changes how many frames fit in ten minutes.](docs/images/nightshift-demo.gif)

- **Preview an app** beside chat with HTML, CSS, JavaScript, or SVG.
- **Test Python on Windows** inside a restricted AppContainer with bounded memory. [Check sandbox isolation](docs/GUIDE.md#check-the-code-sandbox).
- **Get a second opinion** from another installed model using the same prompt and sources.
- **Review a Git diff** in [Projects](docs/PROJECTS.md). Queue follow-ups, fork a thread, or compare proposals from multiple agents. Run locally with Offline Lock or approve an external CLI in a managed worktree.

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

## 5. Connect Claude Code, Codex CLI, or your editor

Start a model in Studio, then point your client at BenchLM’s local **OpenAI Responses &amp; Chat Completions** (`/v1`) and **Anthropic Messages** (`/v1/messages`) endpoints on `127.0.0.1:4141`. Watch requests and tool calls in **Monitor &amp; Logs**. External clients have their own permissions and network settings.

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
<summary><strong>Connect Codex CLI (<code>~/.codex/config.toml</code>)</strong></summary>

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

**Start with the memory you have available.** The Setup wizard shows how much is free. RAM is the working space your apps share. Many graphics cards have their own memory, called VRAM. A longer conversation also takes up space, so leave room for the other apps you use.

The numbers in names like 1.5B and 7B describe model size in billions of parameters. The suggestions below are estimates. We have yet to verify them on physical laptops and smaller GPUs.

| Your PC or task | Where to start |
| --- | --- |
| CPU-only laptop or integrated graphics | Try Qwen 2.5 Coder 1.5B first. Compare 3B if you have room. |
| 4–8 GB gaming GPU | Start with Qwen 2.5 Coder 3B. Check the estimated fit before trying a 7B model. |
| 8–12 GB GPU with plenty of system RAM | Try a 7B model first. Larger models such as Qwen 3 30B-A3B can split work between GPU and RAM. Check the [measured memory peaks](docs/benchmarks/8-12-gib.md) before downloading. |
| Scans, charts, and screenshots | Start with Qwen 2.5 VL 3B and its matching vision projector. |

Our [published tests](docs/benchmarks/8-12-gib.md) used memory limits on a 16 GiB RTX 5070 Ti. We welcome [measurements from everyday PCs](docs/guide/models.md#share-a-physical-pc-result), especially laptops and integrated graphics.

Already have a model file? BenchLM checks GGUF files, split parts, templates, and required vision projectors before launch.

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
| **Offline Lock** | Blocks non-loopback connections in BenchLM’s Python process and prevents new external Projects runs. Other programs can still connect. |
| **Private Session** | Keeps temporary chats out of saved disk history, benchmark history, and Private Memory. |
| **Verified downloads** | Every catalog model and engine archive is verified against pinned SHA-256 checksums. |
| **Redacted exports** | Masks common sensitive patterns and custom terms. Review the exported copy before sharing. |
| **AppContainer Python isolation** | Windows restricts generated Python using AppContainer. Isolated Python execution is unavailable in the macOS and Ubuntu previews. |

*Note: Local chat, space, memory, workflow, and benchmark SQLite databases under `BENCHLM_HOME` are unencrypted on disk; external CLIs in Projects run only with explicit approval and use their own permissions. [Full privacy &amp; security details](docs/guide/privacy.md)*

---

<a id="terminal-workspace"></a>

## Prefer the terminal?

Launch the full keyboard-driven workspace (**Chat**, **Models**, **Activity**, **Logs**, and **Connect**) or attach to a running Studio engine with `--attach`:

```powershell
.\benchlm-cli.exe terminal
```

<img src="docs/images/terminal-activity.png" alt="BenchLM Terminal Activity view showing a completed local request, GPU memory, system RAM, and response timings" width="960">

---

## For developers

Run from source on Windows with Python 3.10+ and PowerShell.

```powershell
git clone https://github.com/bryanbans/BenchLM.git
cd BenchLM
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\benchlm.exe run --app
```

Development currently focuses on Windows x64. [Linux and macOS previews are paused](docs/PLATFORM-VALIDATION.md).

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
