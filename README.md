<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Your own personal, powerful AI.<br>Right on your computer.</h1>

<p align="center"><a href="#up-and-running-in-3-steps"><strong>Up and running in 3 steps</strong></a></p>

<p align="center">
  <strong>Chat, write &amp; run code, and work with images, documents, and media—100% locally.</strong><br>
  Smart with your hardware &nbsp;·&nbsp; Secure on your machine &nbsp;·&nbsp; Safe by design
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.8.1/BenchLM-0.8.1-windows-x64.zip"><strong>⬇ Download for Windows x64</strong></a>
</p>

<p align="center">
  <a href="#see-benchlm-in-action">Demos</a> &nbsp;·&nbsp;
  <a href="#what-you-can-do">What You Can Do</a> &nbsp;·&nbsp;
  <a href="#smart-secure-safe">Smart, Secure, Safe</a> &nbsp;·&nbsp;
  <a href="#models--hardware">Models</a> &nbsp;·&nbsp;
  <a href="docs/GUIDE.md#hardware">Platform Compatibility</a> &nbsp;·&nbsp;
  <a href="docs/benchmarks/8-12-gib.md">View Benchmarks</a>
</p>

<p align="center">
  <sub>Free &amp; Open Source (MIT) &nbsp;·&nbsp; No Account or Subscription &nbsp;·&nbsp; Works offline after setup</sub>
</p>

<br>

<p align="center">
  <img src="docs/images/workbench-showcase.png" alt="BenchLM Desktop Studio — local vision, sandboxed Python execution, Private Spaces, and live interactive HTML/SVG preview" width="1080">
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pillars-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/pillars-light.svg">
    <img src="docs/images/pillars-light.svg" width="1080" alt="Chat and Reason, Code and Build, Media, Images and Files">
  </picture>
</p>

---

## See BenchLM in action

### Ask a PDF a question with Offline Lock on

How much does a crew stuck waiting for materials cost per hour? BenchLM finds **$310 per hour** and cost code **99-STANDBY** in a sample construction procedure. Follow the citation to page 2, then open the original PDF page in BenchLM.

<details>
<summary><strong>Watch the offline PDF demo</strong></summary>

<p align="center">
  <img src="docs/images/offline-pdf-demo.gif" alt="With Offline Lock on, BenchLM answers $310 per hour under code 99-STANDBY, then opens page 2 of the sample PDF." width="1120">
</p>

[Open the sample PDF](examples/construction-ops/Job-Start-Procedure.pdf)

</details>

### Build and try an interactive tool in chat

Ask a local coding model for a color mixer. BenchLM opens the generated HTML in Live Preview, where you can move the slider and watch the swatch and color value change.

<details>
<summary><strong>Watch the interactive preview demo</strong></summary>

<p align="center">
  <img src="docs/images/live-preview-demo.gif" alt="BenchLM generates a color mixer, then the slider changes the swatch and color value from amber to violet in Live Preview." width="1260">
</p>

</details>

---

<a id="what-you-can-do"></a>
## Chat. Code. Work with media &amp; files.

### 💬 Chat, reason, and learn without limits
- **Top open models on your own PC:** Run **Qwen 3**, **DeepSeek-R1**, **Gemma 3**, **Llama 3.3**, or a compatible custom `.gguf` model with zero message caps, zero accounts, and zero cloud lag.
- **Modes &amp; reusable assistants:** Switch in one click between **Everyday Assistant**, **Personal Tutor** *(quizzes you one scenario at a time and cites your notes)*, **Prepare Questions &amp; Figures**, and **Spot Gaps &amp; Checklists**—or give any Space standing instructions and copy them to another Space.
- **1-Click Second Opinion:** Click **Second opinion** to compare an answer with a second local model and spot differences in numbers, logic, or clauses.

### 💻 Write code, preview live apps, and power your dev tools
- **Live interactive split preview:** Generate HTML, CSS, Canvas, and SVG dashboards, games, or diagrams and interact with them immediately in BenchLM's side-by-side preview pane.
- **1-Click isolated Python execution:** Run calculations, data analysis, and Python scripts in a kernel-isolated sandbox and see their output in chat.
- **Local OpenAI &amp; Anthropic APIs built in:** Point **Claude Code**, **Continue**, **Cline**, or **Aider** to `http://127.0.0.1:4141` for local streaming, vision, and tool calls—with live token/s and VRAM telemetry.

### 🖼️ Work with images, visual media, and real Office documents
- **Local vision for images &amp; media:** Drop in UI mockups, screenshots, photos, charts, and diagrams with local multimodal models (**Qwen 2.5 VL**, **Gemma 3 Vision**) to inspect layouts, extract text, or debug visually.
- **Native PDF, Word, Excel, &amp; email support:** Attach **`.pdf`**, **`.docx`**, **`.xlsx`**, **`.csv`**, **`.eml`**, Markdown, and code files directly. Answers can cite retrieved sources with clickable `[Source: file, p. X]` references and previews of original PDF pages.
- **Private Spaces, guided samples &amp; Working Briefs:** Organize entire project folders into persistent local **Spaces** with instant on-device search, try built-in sample Spaces *(construction, law school, retirement)*, and pin findings or checklists into a clean, printable **Working Brief**.
- **Local MCP connectors:** Pull in text from a selected local folder or trusted local MCP server—preview the result before attaching it to your chat. [Set up a connector](docs/GUIDE.md#use-an-mcp-connector)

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

### 🧠 Smart — Tuned automatically for your hardware
- **Know before you download:** BenchLM detects your **NVIDIA CUDA, AMD/Intel Vulkan, Apple Metal, or CPU** hardware and recommends a model, weight quantization, cache precision, and context window based on available memory and storage.
- **GPU + RAM + SSD tiered execution:** Keeps inference fully on the GPU when the model and runtime memory fit. For larger models, BenchLM uses **GPU VRAM → System RAM → SSD `--mmap`** as needed. It reads expert sizes from installed MoE GGUFs and reserves GPU headroom for your other apps.
- **Quality by default:** Use FP16 cache with **Quality**, or opt into **Balanced** or **Max Speed** to reduce memory use. See the active cache, context, and placement in Model settings. [Compare profiles on your machine](docs/GUIDE.md#performance-profiles).
- **Measured benchmarks, not guesswork:** Measure prompt processing, generation speed, first-token latency, and peak VRAM. The [8–12 GiB hardware benchmarks](docs/benchmarks/8-12-gib.md) compare BenchLM with llama.cpp `b13041` and report verified context, coding completion, and tool-call results alongside speed and memory.

<details>
<summary><strong>See side-by-side local model verification</strong></summary>

<br>

[![Comparing two local models side by side in BenchLM](docs/images/model-comparison.png)](docs/images/model-comparison.png)

*Compare speed, memory footprint, and pass rates across two local models on the exact tasks you care about. [Learn more in the Technical Guide](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2).*

</details>

### 🔒 Secure — Runs on your hardware, even with Wi-Fi off
- **100% on-device (`127.0.0.1`):** Your prompts, code, images, and documents stay on your computer. No accounts, no telemetry, no cloud sync.
- **In-app Offline Lock &amp; Private Sessions:** Once your model is downloaded, unplug Ethernet or turn off Wi-Fi anytime—or flip **Offline Lock** in BenchLM's top bar to block all external network sockets in software while keeping your PC online. Toggle **Private Session** whenever you want zero chat history saved to disk.

[Watch a PDF round trip with Offline Lock on](#ask-a-pdf-a-question-with-offline-lock-on).

### 🛡️ Safe — Isolated code sandbox &amp; verified downloads
- **Zero-capability OS kernel sandbox:** AI-generated Python runs inside a Windows AppContainer + Job Object (or Linux `bwrap` / macOS `sandbox-exec`) with **zero network access**, **zero access to your personal files**, and a strict 512 MiB memory cap.
- **Cryptographically verified models:** Every catalog download and vision projector is verified against pinned **SHA-256** checksums with pause/resume and automatic corrupt-partial recovery.
- **1-Click personal-ID masking:** Scrub SSNs, account numbers, emails, and phone numbers locally before printing or exporting a Working Brief.

---

<a id="models--hardware"></a>
## Up and running in 3 steps

1. **Download &amp; extract** the **[Windows x64 standalone release](https://github.com/bryanbans/BenchLM/releases/download/v0.8.1/BenchLM-0.8.1-windows-x64.zip)** *(no Python or command line needed)*.
2. **Open `BenchLM.exe`.** Follow guided setup to install the local engine and download a model suited to your hardware.
3. **Start chatting, coding, or dropping in images &amp; files**—online or completely offline.

### Ready-to-run local model catalog *(plus compatible custom GGUFs)*

| Model | Capabilities | Download | Ideal For |
| :--- | :--- | ---: | :--- |
| **Qwen 2.5 Coder 7B** | Code · Chat | 3.55–5.08 GB | Fast everyday coding and chat, with Q3_K_M, Q4_K_M, and Q5_K_M options |
| **Qwen 2.5 VL 7B** | Vision · Media · Chat | 5.15 GB + projector | Screenshots, UI sketches, photos, diagrams, &amp; visual OCR |
| **Gemma 3 12B Vision** | Vision · Chat · Code | 7.60 GB + projector | High-detail image understanding, writing, &amp; multimodal tasks |
| **DeepSeek-R1 Distill 14B** | Reasoning · Code · Chat | 8.37 GB | Step-by-step problem solving, math, &amp; architecture debugging |
| **Qwen 3 30B-A3B (MoE)** | Code · Chat | 17.28 GB | High-speed 30B quality (3B active) via GPU + System RAM MoE offload |
| **Qwen 2.5 Coder 32B** | Code · Chat | 18.49 GB | Heavyweight local software engineering across GPU + RAM |
| **Llama 3.3 70B** | Chat · Code | 39.60 GB | Flagship 70B local reasoning via GPU + RAM + SSD tiered execution |

---

## For developers &amp; power users

Run from source or use the standalone `benchlm-cli.exe` terminal tool included in every release:

```powershell
# Clone and launch the desktop studio from source (Python 3.10+)
git clone https://github.com/bryanbans/BenchLM.git
cd BenchLM
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\benchlm.exe run --app
```

- **[Guided Real-World Workflows & Sample Files](examples/README.md)** — Try built-in multi-file Spaces (`.pdf`, `.docx`, `.xlsx`), tutoring, and checklists
- **[Connect Claude Code, Continue, Cline, &amp; Aider](docs/GUIDE.md#connect-coding-tools)** — Local OpenAI `/v1` &amp; Anthropic `/v1/messages` API guide
- **[Hardware Matrix, Memory Planner, &amp; Sandboxed Benchmarks](docs/GUIDE.md)** — Full technical documentation &amp; CLI reference
- **[Release Notes &amp; SHA-256 Checksums](https://github.com/bryanbans/BenchLM/releases/latest)**

---

<p align="center">
  <strong>Ready for your own personal AI on your PC?</strong><br>
  ⭐ Star this repo to help more builders &amp; creators discover local AI &nbsp;·&nbsp;
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>
