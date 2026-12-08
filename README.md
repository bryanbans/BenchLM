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
  <strong>Chat, write and run code, and work with images and documents. Everything stays on your PC.</strong><br>
  Smart with your hardware &nbsp;·&nbsp; Secure on your machine &nbsp;·&nbsp; Safe by design
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.8.1/BenchLM-0.8.1-windows-x64.zip"><strong>⬇ Download for Windows x64</strong></a>
</p>

<p align="center">
  <a href="#see-benchlm-in-action">Demos</a> &nbsp;·&nbsp;
  <a href="#what-you-can-do">What You Can Do</a> &nbsp;·&nbsp;
  <a href="#smart-secure-safe">Smart, Secure, Safe</a> &nbsp;·&nbsp;
  <a href="#models">Models</a> &nbsp;·&nbsp;
  <a href="docs/GUIDE.md#hardware">Platform Compatibility</a> &nbsp;·&nbsp;
  <a href="docs/benchmarks/8-12-gib.md">Benchmarks</a>
</p>

<p align="center">
  <sub>Free and open source (MIT) &nbsp;·&nbsp; No account or subscription &nbsp;·&nbsp; Works offline after setup</sub>
</p>

<br>

<p align="center">
  <img src="docs/images/workbench-showcase.png" alt="BenchLM Desktop Studio with local vision, sandboxed Python, Private Spaces, and live HTML/SVG preview" width="1080">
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

How much does it cost when a crew stands around waiting for materials? BenchLM finds the answer in a sample construction procedure: **$310 per hour**, billed to cost code **99-STANDBY**. Click the citation to jump to page 2 of the original PDF.

<details>
<summary><strong>Watch the offline PDF demo</strong></summary>

<p align="center">
  <img src="docs/images/offline-pdf-demo.gif" alt="With Offline Lock on, BenchLM answers $310 per hour under code 99-STANDBY, then opens page 2 of the sample PDF." width="1120">
</p>

[Open the sample PDF](examples/construction-ops/Job-Start-Procedure.pdf)

</details>

### Build an interactive tool, then use it right away

Ask a local coding model for a color mixer. BenchLM opens the result in Live Preview, where you can drag the slider and watch the color change.

<details>
<summary><strong>Watch the interactive preview demo</strong></summary>

<p align="center">
  <img src="docs/images/live-preview-demo.gif" alt="BenchLM generates a color mixer, then the slider changes the swatch and color value from amber to violet in Live Preview." width="1260">
</p>

</details>

---

<a id="what-you-can-do"></a>
## Chat. Code. Work with images and files.

### 💬 Chat, reason, and learn
- **Leading open models on your own PC.** Run **Qwen 3**, **DeepSeek-R1**, **Gemma 3**, **Llama 3.3**, or your own compatible `.gguf` model. No message caps, no account, no waiting on a server.
- **Assistants built for the job.** Switch between **Everyday Assistant**, **Personal Tutor** (quizzes you one question at a time and cites your notes), **Prepare Questions & Figures**, and **Spot Gaps & Checklists**. Give any Space its own standing instructions and reuse them in another.
- **Get a second opinion.** Run the same question through a second local model and see where the numbers, logic, or wording differ.

### 💻 Write code, preview apps, and power your dev tools
- **Live preview, side by side.** Ask for an HTML, CSS, Canvas, or SVG dashboard, game, or diagram, and use it right next to the chat.
- **Run Python safely.** Run calculations, data analysis, and scripts in an isolated sandbox and see the output in chat.
- **Local APIs for your coding tools.** Point **Claude Code**, **Continue**, **Cline**, or **Aider** at `http://127.0.0.1:4141` for streaming, vision, and tool calls. Watch tokens per second and VRAM use live.

### 🖼️ Work with images and real Office documents
- **See what you see.** Drop in screenshots, UI mockups, photos, charts, and diagrams. Local vision models (**Qwen 2.5 VL**, **Gemma 3 Vision**) can read the text, explain the layout, or help you debug what's on screen.
- **PDF, Word, Excel, and email.** Attach **`.pdf`**, **`.docx`**, **`.xlsx`**, **`.csv`**, **`.eml`**, Markdown, and code files. Answers cite their sources as `[Source: file, p. X]`, and you can click through to the original PDF page.
- **Private Spaces and Working Briefs.** Keep each project's files in a local **Space** with fast on-device search. Try the built-in samples (construction, law school, retirement), then pin key findings and checklists to a printable **Working Brief**.
- **Local MCP connectors.** Pull text from a local folder or a trusted local MCP server, and preview it before it goes into your chat. [Set up a connector](docs/GUIDE.md#use-an-mcp-connector)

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

### 🧠 Smart: tuned to your hardware automatically
- **Know before you download.** BenchLM detects **NVIDIA CUDA, AMD and Intel Vulkan, Apple Metal, or CPU-only** hardware. It then recommends a model, quantization, cache precision, and context length that fit your memory and storage.
- **Bigger models than your GPU alone can hold.** When a model fits in VRAM, it runs entirely on the GPU. When it doesn't, BenchLM spreads it across **GPU VRAM, system RAM, and SSD**. For mixture-of-experts models it places expert layers deliberately and leaves GPU headroom for your other apps.
- **Quality first, speed when you want it.** The default **Quality** profile uses a full-precision FP16 cache. Switch to **Balanced** or **Max Speed** to save memory, and see the active cache, context, and placement in Model settings. [Compare profiles on your machine](docs/GUIDE.md#performance-profiles).
- **Real measurements, published in full.** Measure prompt speed, generation speed, time to first token, and peak VRAM on your own machine. Our [8–12 GiB benchmarks](docs/benchmarks/8-12-gib.md) put BenchLM side by side with llama.cpp `b13041` and report coding, tool-call, and long-context results along with speed and memory, including the runs where BenchLM came in behind.

<details>
<summary><strong>See two local models compared side by side</strong></summary>

<br>

[![Comparing two local models side by side in BenchLM](docs/images/model-comparison.png)](docs/images/model-comparison.png)

*Compare speed, memory use, and pass rates for two local models on the tasks you care about. [Learn more in the Technical Guide](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2).*

</details>

### 🔒 Secure: runs on your computer, even with Wi-Fi off
- **Everything stays local.** BenchLM serves models only on your own machine (`127.0.0.1`). Your prompts, code, images, and documents never leave it. No account, no usage tracking, no cloud sync.
- **Offline Lock and Private Sessions.** Once your model is downloaded, you can disconnect from the internet entirely. Or keep your PC online and turn on **Offline Lock** in the top bar, which blocks BenchLM itself from making any internet connection. Turn on **Private Session** when you don't want the chat saved at all.

[Watch the PDF demo with Offline Lock on](#ask-a-pdf-a-question-with-offline-lock-on).

### 🛡️ Safe: sandboxed code and verified downloads
- **AI-written code can't touch your files.** Generated Python runs in an operating-system sandbox (Windows AppContainer with a Job Object, Linux `bwrap`, or macOS `sandbox-exec`). It has no network access, no access to your personal files, and a 512 MiB memory limit.
- **Verified model downloads.** Every catalog model and vision add-on is checked against a pinned **SHA-256** checksum. Interrupted downloads resume, and corrupted partial files are detected and recovered automatically.
- **Hide personal details before you share.** Mask Social Security numbers, account numbers, email addresses, and phone numbers before you print or export a Working Brief.

---

## Up and running in 3 steps

1. **Download and unzip** the **[Windows x64 release](https://github.com/bryanbans/BenchLM/releases/download/v0.8.1/BenchLM-0.8.1-windows-x64.zip)**. No Python or command line needed.
2. **Open `BenchLM.exe`.** Guided setup installs the local engine and downloads a model that fits your hardware.
3. **Start chatting, coding, or dropping in images and files**, online or fully offline.

<a id="models"></a>
### Ready-to-run models *(or bring your own GGUF)*

| Model | Good at | Download | Best for |
| :--- | :--- | ---: | :--- |
| **Qwen 2.5 Coder 7B** | Code · Chat | 3.55–5.08 GB | Fast everyday coding and chat. Choose Q3_K_M, Q4_K_M, or Q5_K_M |
| **Qwen 2.5 VL 7B** | Vision · Chat | 5.15 GB + vision add-on | Screenshots, UI sketches, photos, diagrams, and reading text in images |
| **Gemma 3 12B Vision** | Vision · Chat · Code | 7.60 GB + vision add-on | Detailed image understanding, writing, and mixed image and text tasks |
| **DeepSeek-R1 Distill 14B** | Reasoning · Code · Chat | 8.37 GB | Step-by-step problem solving, math, and debugging hard problems |
| **Qwen 3 30B-A3B (MoE)** | Code · Chat | 17.28 GB | 30B-class answers at small-model speed (3B active), using GPU plus system RAM |
| **Qwen 2.5 Coder 32B** | Code · Chat | 18.49 GB | Serious local software engineering across GPU and RAM |
| **Llama 3.3 70B** | Chat · Code | 39.60 GB | The largest model in the catalog, using GPU, RAM, and SSD together |

---

## For developers and power users

Run from source, or use `benchlm-cli.exe`, the standalone terminal tool included in every release:

```powershell
# Clone and launch the desktop app from source (Python 3.10+)
git clone https://github.com/bryanbans/BenchLM.git
cd BenchLM
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\benchlm.exe run --app
```

- **[Real-world workflows and sample files](examples/README.md):** multi-file Spaces (`.pdf`, `.docx`, `.xlsx`), tutoring, and checklists
- **[Connect Claude Code, Continue, Cline, and Aider](docs/GUIDE.md#connect-coding-tools):** guide to the local OpenAI `/v1` and Anthropic `/v1/messages` APIs
- **[Hardware, memory planning, and benchmarks](docs/GUIDE.md):** full technical documentation and CLI reference
- **[Release notes and SHA-256 checksums](https://github.com/bryanbans/BenchLM/releases/latest)**

---

<p align="center">
  <strong>Try it on your own PC.</strong><br>
  ⭐ Star the repo if BenchLM is useful to you &nbsp;·&nbsp;
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>
