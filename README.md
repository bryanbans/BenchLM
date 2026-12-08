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
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.8.1/BenchLM-0.8.1-windows-x64.zip"><strong>⬇ Download for Windows x64</strong></a>
  &nbsp;·&nbsp;
  <a href="#up-and-running-in-3-steps"><strong>Up and running in 3 steps</strong></a>
</p>

<p align="center">
  <a href="#why-benchlm">Why BenchLM</a> &nbsp;·&nbsp;
  <a href="#see-it-in-action">Demos</a> &nbsp;·&nbsp;
  <a href="#what-you-can-do">Features</a> &nbsp;·&nbsp;
  <a href="#smart-secure-safe">Smart, Secure, Safe</a> &nbsp;·&nbsp;
  <a href="#models">Models</a> &nbsp;·&nbsp;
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
- **Run models bigger than your GPU.** It spreads large models across GPU, system RAM, and SSD. A 30B mixture-of-experts model ran at about 43 tokens per second within a 12 GiB VRAM budget in [published benchmarks](docs/benchmarks/8-12-gib.md).
- **Answers grounded in your files.** Ask questions across PDFs, Word documents, spreadsheets, and email. Every answer links back to the exact page it came from.
- **Code that runs, not just code that prints.** Generated apps open in a live preview, and Python runs in a locked-down sandbox with the output right in the chat.
- **One local model for all your tools.** Claude Code, Continue, Cline, and Aider connect through built-in OpenAI- and Anthropic-compatible APIs.
- **Private by design.** Nothing leaves your machine. One switch blocks BenchLM from the internet entirely.

---

<a id="see-it-in-action"></a>
## See it in action

### Chat with your documents, completely offline

Turn on Offline Lock, drop in a PDF, and ask a question. BenchLM answers with a citation to the exact page, and one click opens the original document to prove it.

<details>
<summary><strong>Watch the offline document demo</strong></summary>

<p align="center">
  <img src="docs/images/offline-pdf-demo.gif" alt="With Offline Lock on, BenchLM answers a question from a PDF and opens the cited page." width="1120">
</p>

</details>

### Build an app in chat and use it immediately

Ask for a tool, game, or dashboard. BenchLM renders the code in a live preview beside the chat, so you can click, drag, and test it without leaving the conversation.

<details>
<summary><strong>Watch the live preview demo</strong></summary>

<p align="center">
  <img src="docs/images/live-preview-demo.gif" alt="BenchLM generates a color mixer app and the user tests it in Live Preview." width="1260">
</p>

</details>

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
- **Drop-in local API.** Point **Claude Code**, **Continue**, **Cline**, or **Aider** at `http://127.0.0.1:4141` for streaming, vision, and tool calls, with live tokens per second and VRAM monitoring.

### 🖼️ Images and documents
- **Local vision.** Screenshots, mockups, photos, charts, and diagrams. Read the text, explain the layout, or debug what's on screen with **Qwen 2.5 VL** or **Gemma 3 Vision**.
- **Real file support.** **`.pdf`**, **`.docx`**, **`.xlsx`**, **`.csv`**, **`.eml`**, Markdown, and source code, with clickable page-level citations.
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
- **Automatic setup.** Detects **NVIDIA CUDA, AMD and Intel Vulkan, Apple Metal, or CPU-only** systems and picks the model, quantization, cache precision, and context length that fit.
- **GPU, RAM, and SSD working together.** Models that fit in VRAM run fully on the GPU. Larger ones spill over to system RAM and SSD, with mixture-of-experts layers placed deliberately and headroom left for your other apps.
- **Your choice of quality or speed.** **Quality** is the default. **Balanced** and **Max Speed** trade some precision for lower memory use. [Compare them on your machine](docs/GUIDE.md#performance-profiles).
- **Honest benchmarks.** Measure speed, latency, and VRAM yourself, or read the [published results](docs/benchmarks/8-12-gib.md). They compare BenchLM with llama.cpp on coding, tool calls, and long prompts, and they include the runs BenchLM lost.

<details>
<summary><strong>Compare two models side by side</strong></summary>

<br>

[![Comparing two local models side by side in BenchLM](docs/images/model-comparison.png)](docs/images/model-comparison.png)

*Test two local models on the same tasks and compare speed, memory, and pass rates. [Learn more](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2).*

</details>

### 🔒 Secure: your data stays on your machine
- **100% local.** Models run on `127.0.0.1`. No account, no usage tracking, no cloud sync.
- **Offline Lock.** One toggle blocks BenchLM from making any internet connection, even while the rest of your PC stays online.
- **Private Sessions.** Chat without saving any history to disk.

### 🛡️ Safe: guardrails you don't have to think about
- **Locked-down code execution.** AI-generated Python runs in an OS-level sandbox (Windows AppContainer, Linux `bwrap`, or macOS `sandbox-exec`) with no network, no access to your files, and a 512 MiB memory cap.
- **Verified downloads.** Every catalog model is checked against a pinned SHA-256 checksum. Interrupted downloads resume automatically.
- **Built-in redaction.** Mask Social Security numbers, account numbers, emails, and phone numbers before you share a brief.

---

## Up and running in 3 steps

1. **Download and unzip** the **[Windows x64 release](https://github.com/bryanbans/BenchLM/releases/download/v0.8.1/BenchLM-0.8.1-windows-x64.zip)**. No Python or command line needed.
2. **Open `BenchLM.exe`.** Guided setup installs the engine and downloads a model that fits your hardware.
3. **Start working.** Chat, code, or drop in images and files, online or fully offline.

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

Platform support and verification status are listed in the [compatibility guide](docs/GUIDE.md#hardware).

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

<p align="center">
  <strong>Private, capable AI on hardware you already own.</strong><br>
  ⭐ Star the repo if BenchLM is useful to you &nbsp;·&nbsp;
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>
