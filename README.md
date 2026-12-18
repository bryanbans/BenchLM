<h1 align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-hero-mobile.png">
    <img src="docs/images/readme-hero.png" alt="BenchLM — Local AI, from first chat to full control. Guided setup without a terminal and model recommendations that fit your PC. Full-quality defaults, benchmarks and fine-grained control for power users. Chat privately, work with files, write code and connect your tools on Windows. Real Studio screens show guided model selection and measured configuration comparisons.">
  </picture>
</h1>

<p align="center">
  <strong>Local AI studio and inference workbench for Windows x64</strong><br>
  Get your first model running without a terminal, then chat, code, benchmark and tune as your needs grow.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.1/BenchLM-0.36.1-windows-x64-setup.exe"><img src="https://img.shields.io/badge/Download%20BenchLM-Windows%20x64-2563eb?style=for-the-badge&logo=windows&logoColor=white" height="36" alt="Download BenchLM for Windows x64"></a>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.1/BenchLM-0.36.1-windows-x64.zip">Portable ZIP</a> ·
  <a href="https://github.com/bryanbans/BenchLM/releases/tag/v0.36.1">v0.36.1 release notes</a> ·
  <a href="docs/guide/start.md#verify-the-windows-download">Verify download</a>
</p>

<p align="center">
  Free and open source (MIT) · Works offline · No account, subscription or terminal required
</p>

<p align="center">
  <a href="#quick-start">Get started</a> · <a href="#basic-or-power">Basic &amp; Power</a> · <a href="#hardware">Models</a> · <a href="#full-quality">Quality</a> · <a href="#benchmarks">Performance</a> · <a href="#coding-tools">Coding tools</a> · <a href="docs/README.md">User guide</a>
</p>

<a id="why-benchlm"></a>
<a id="what-benchlm-does"></a>
<a id="what-you-can-do"></a>
<a id="who-is-benchlm-for"></a>
<a id="quick-start"></a>
<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>
<a id="see-it-in-action"></a>
<a id="get-started-on-windows"></a>
<a id="start-your-first-local-session"></a>
## Your first local AI session, with no terminal

Install BenchLM and let the setup wizard do the groundwork. It checks your PC, installs or reuses the local engine with your approval, recommends a model for chat, coding or images, and lets you test a local reply before opening Studio.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-setup-mobile.webp">
    <img src="docs/images/readme-setup.webp" alt="The Studio setup wizard detects hardware, lets you choose chat, coding or images, and tests a recommended local model before starting a session.">
  </picture>
</p>

1. [Download the Windows x64 installer](https://github.com/bryanbans/BenchLM/releases/download/v0.36.1/BenchLM-0.36.1-windows-x64-setup.exe) or [portable ZIP](https://github.com/bryanbans/BenchLM/releases/download/v0.36.1/BenchLM-0.36.1-windows-x64.zip) and [verify your download](docs/guide/start.md#verify-the-windows-download).
2. Choose your task, review the engine and model, and approve the downloads you need.
3. Test your model and open a chat, or start your first benchmark.

The package includes Python. Initial engine and model downloads require a connection. The installer is unsigned, so Windows may display an unknown-publisher warning.

[Setup walkthrough](docs/guide/start.md) · [Watch the guided setup](docs/images/setup-240.gif) · [Troubleshooting](docs/guide/help.md)

<a id="basic-or-power"></a>
### Basic and Power — one workspace, two levels of control

- **Basic** is the default, focused workspace for guided model recommendations, everyday chat, working with files and writing code.
- **Power** reveals manual GPU, memory and context controls, live hardware monitoring, API activity and runtime logs, custom task benchmarks, Git review and external-agent tools.

Automatic model routing, **Benchmark My PC**, **Optimize My PC**, performance profiles and **Connect to BenchLM** work in both modes. Use the **Basic / Power** selector in the Studio header whenever you want more or fewer controls. Your models and conversations stay in place.

<a id="hardware"></a>
<a id="models"></a>
<a id="will-it-run-on-my-pc"></a>
<a id="a-model-that-fits-your-pc"></a>
<a id="model-fit"></a>
<a id="bring-your-hardware-and-your-models"></a>
## Get a model that fits your PC

BenchLM checks **available GPU memory, system RAM and disk space** before you download anything. Choose a task, and it recommends a model and size that fit your hardware. Review the memory estimate and context options or explore more models on Hugging Face.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-models-mobile.webp">
    <img src="docs/images/readme-models.webp" alt="Studio recommends a model and estimates memory and storage. The GGUF importer checks file completeness, architecture, quantization, tokenizer, vision projector and memory fit.">
  </picture>
</p>

Windows x64 is required, and a dedicated GPU is optional. For a 4K context, start with a small 1.5B model on a CPU-only PC with around 4 GiB of free RAM, or explore 3B and 7B options with 8 GiB or more. Dedicated GPUs can use BenchLM's acceleration check and GPU/RAM placement.

NVIDIA CUDA, CPU and Vulkan support are available, including AMD and Intel graphics through Vulkan. Native AMD HIP remains experimental, with physical discrete AMD validation pending.

<a id="your-own-models"></a>
### Use the GGUF files you already own

Open a GGUF directly from any folder. **No copying, converting, repacking or surprise downloads.** Compatible split files, vision models and newer tensor formats such as NVFP4 can run through the engine.

Catalog downloads are pinned to exact repository revisions, checked against their expected size and SHA-256, and recorded with license information. Stale BenchLM temporary extraction folders are cleaned up at startup and uninstall.

[Choose a model and check your hardware](docs/guide/models.md) · [Open your own GGUF](docs/GUIDE.md#open-your-own-gguf) · [Check acceleration](docs/GUIDE.md#acceleration-check)

<a id="full-quality"></a>
<a id="full-quality-with-every-setting-shown"></a>
<a id="your-model-your-quality-settings"></a>
<a id="full-model-quality-comes-first"></a>
<a id="full-quality-by-default-every-setting-explained"></a>
## Full quality by default. No hidden quality cuts.

Whether you chose a recommendation or brought your own model, **Quality (lossless)** uses the model's published weights, an FP16 KV cache and unrestricted reasoning within your request's limits.

**BenchLM never uses hidden quality cuts to gain speed.** It won't skip experts or layers, silently lower cache precision, override the sampling settings sent by your app, or cut reasoning and replies short to report faster results. Prompts that exceed the context window are rejected.

Open **Model settings** in Studio or run `benchlm-cli status` to inspect every engine setting in effect, including the actual runtime command in the CLI. Each is marked **Full quality**, **Wording may vary**, **Reduced precision** or **Can change answers**.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-quality-mobile.webp">
    <img src="docs/images/readme-quality.webp" alt="Four actual quality labels. Full quality: placement, flash attention and context size. Wording may vary: parallel requests and prompt-cache reuse. Reduced precision: Q8_0 or Q4_0 KV cache. Can change answers: reasoning turned off or capped.">
  </picture>
</p>

Lower-precision caches and reasoning limits are your choice. Select Balanced (Q8_0 cache), Max Speed (Q4_0 cache) or a reasoning limit if you want to explore those trade-offs. BenchLM labels their quality impact and lets you compare coding and tool-call pass rates alongside speed before switching.

[Quality guarantees and evidence](docs/ROADMAP-EVIDENCE.md#settings-in-effect-in-v0340) · [Performance profiles](docs/GUIDE.md#performance-profiles) · [Every effective setting](docs/GUIDE.md#see-every-setting-in-effect) · [Compare profiles on your PC](docs/GUIDE.md#compare-profiles-on-your-machine)

<a id="benchmarks"></a>
<a id="what-can-my-pc-run"></a>
<a id="coding-results"></a>
<a id="a-30b-model-an-8-gib-gpu-memory-budget"></a>
<a id="run-bigger-models-within-your-memory-budget"></a>
## Run a 30B model at 8–16 GiB VRAM targets

BenchLM splits mixture-of-experts (MoE) models across GPU and CPU, keeping attention on the GPU when applicable and placing expert weights according to available memory. In [v0.36.0](https://github.com/bryanbans/BenchLM/releases/tag/v0.36.0), experts in system RAM can be loaded into pinned memory on CUDA when sufficient RAM is free.

Qwen3 30B-A3B generated roughly **42–47 tokens/s** in the published 8–12 GiB software-budget runs. Pinned-memory loading improved 12K prompt processing by up to **39%**.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-performance-mobile.webp">
    <img src="docs/images/readme-performance.webp" alt="Qwen3 30B-A3B 12K prompt processing improved from 2,741 to 3,670 tokens/s at 8 GiB (+34%), from 2,744 to 3,826 at 12 GiB (+39%), and from 4,288 to 5,142 on the full 16 GiB card (+20%). Short-prompt generation after pinned loading was 44.0, 47.1 and 84.6 tokens/s respectively.">
  </picture>
</p>

The pinned loader produced identical 300-token answers to three temperature-zero prompts at the 12 GiB budget. A new 0.9 GiB MoE GPU margin prevented Windows shared-memory spills in the measured launches. Earlier spills made prefill up to 20 times slower.

*All three configurations ran on one physical RTX 5070 Ti with 16 GiB VRAM. Physical 8 and 12 GiB cards remain to be tested.* [Full measurements and caveats](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360).

<details>
<summary>Exact benchmark values and test conditions</summary>

| VRAM budget | Mapped 12K prefill | Pinned 12K prefill | Gain | Pinned short-prompt generation |
| --- | ---: | ---: | ---: | ---: |
| 8 GiB | 2,741 tok/s | 3,670 tok/s | +34% | 44.0 tok/s |
| 12 GiB | 2,744 tok/s | 3,826 tok/s | +39% | 47.1 tok/s |
| Full 16 GiB card | 4,288 tok/s | 5,142 tok/s | +20% | 84.6 tok/s |

Qwen3 30B-A3B Q4_K_M (17.28 GiB file), RTX 5070 Ti, Ryzen 7 7800X3D, 63 GiB system RAM, 16K context, FP16 KV cache. Prefill compares pinned and memory-mapped loading at the same placement, and generation differences were within run-to-run variation.

See the [v0.36.0 measurements](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360) and [matched coding study](docs/benchmarks/8-12-gib.md).

</details>

<a id="monitor"></a>
<a id="live-monitor"></a>
<a id="model-routing"></a>
<a id="terminal-workspace"></a>
<a id="see-what-your-pc-is-doing"></a>
<a id="plan-before-you-send"></a>
<a id="a-real-control-room-for-power-users"></a>
## See your hardware working in real time

Select [Power mode](#basic-or-power) in the Studio header, then open **Monitor & Logs** under **Power tools**. Watch prompt processing and generation speed, CPU and GPU load, dedicated and shared GPU memory, RAM, temperature, power, context use and running or queued requests. Actionable warnings help you respond to conditions like low memory, shared-memory spills or excessive temperature.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-controls-mobile.webp">
    <img src="docs/images/readme-controls.webp" alt="Live resource charts and a recorded Codex CLI API request. Two concurrent 400-token replies with a 7B model took 2.78 seconds versus 2.67–2.69 seconds for one on an RTX 5070 Ti, with separate 8K contexts.">
  </picture>
</p>

Manage parallel requests with full context per running request when the model and caches fit on the GPU. Cancel individual requests and clear idle caches. Use hardware-aware routing between installed models and preview context and estimated image tokens before sending. Inspect and manage the engine through the standalone CLI and local administration APIs.

[Live monitoring](docs/GUIDE.md#live-resource-monitor) · [Parallel requests](docs/GUIDE.md#parallel-requests) · [Context planner](docs/GUIDE.md#plan-for-a-specific-request) · [Measured concurrency results](docs/ROADMAP-EVIDENCE.md#parallel-requests-in-v0310)

<a id="benchmark-your-own-pc"></a>
<a id="compare-a-tuning-preset-with-your-baseline"></a>
<a id="track-performance-across-sessions"></a>
<a id="make-the-setup-your-own"></a>
<a id="find-your-pcs-sweet-spot"></a>
## Benchmarks that measure speed and completed work

Use **Benchmark My PC** to measure a baseline, **Optimize My PC** to compare configurations, and **Compare profiles** to measure generation speed alongside coding and tool-call pass rates using the same model and context. You can benchmark your own tasks, track results over time and restore verified presets.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-tuning-mobile.webp">
    <img src="docs/images/readme-tuning.webp" alt="BenchLM Studio benchmark history compares two local runs with speed, first-token latency, startup, RAM, VRAM and answer check results.">
  </picture>
</p>

In the matched 30B coding study, the model passed both tool-call checks, completed a multi-file refactor, and correctly retrieved identifiers from a 12K-token prompt at both GPU budgets. It passed two of three coding tasks per budget. The 8 GiB coding run added 7.15 GiB of GPU memory (8.27 GiB system-wide peak).

[Benchmark and tune your PC](docs/guide/models.md#benchmark-and-tune-your-pc) · [Compare profiles](docs/GUIDE.md#compare-profiles-on-your-machine) · [Benchmark history](docs/guide/models.md#sustained-tests-and-history) · [Coding results and raw reports](docs/benchmarks/8-12-gib.md) · [Reproduce the hardware study](docs/GUIDE.md#matched-hardware-benchmarks)

<a id="safe-updates"></a>
<a id="update-without-losing-a-working-setup"></a>
## Update a working setup with confidence

BenchLM's installed-app updates are optional. The updater verifies a signed checksum and starts the new desktop in the background to check it before switching. The previous app remains one click away in the Start menu.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-updates-mobile.webp">
    <img src="docs/images/readme-updates.webp" alt="Optional installed-app update process checks a signed checksum, confirms the new desktop starts, retains the previous app, and offers a benchmark comparison after an app or engine change.">
  </picture>
</p>

After an app or engine change, BenchLM v0.36.0 and later offer to rerun the same benchmark and display changes in speed, startup, first-token time and answer checks. Use Studio or `benchlm-cli update-check` to verify your setup. The previous-app shortcut uses existing data, and full engine rollback remains on the roadmap.

[Verified updates and recovery](docs/guide/start.md#upgrade-or-uninstall) · [Update benchmark evidence](docs/ROADMAP-EVIDENCE.md#benchmark-check-after-updates) · [Roadmap](docs/ROADMAP.md)

<a id="smart-secure-safe"></a>
<a id="choose-what-stays-private"></a>
<a id="keep-control-of-your-data-and-your-setup"></a>
<a id="document-analysis"></a>
<a id="chat-with-your-documents-completely-offline"></a>
<a id="evidence-based-answers"></a>
<a id="living-knowledge-base"></a>
<a id="private-memory"></a>
<a id="automated-ai-workflows"></a>
<a id="follow-an-answer-back-to-the-source"></a>
<a id="put-local-ai-to-work"></a>
## Put private local AI to work

**Offline Lock** blocks remote connections from BenchLM after your engine and models are installed. **Private Session** keeps new chat messages out of saved history. Work locally with your own models, documents and code.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-workflows-mobile.webp">
    <img src="docs/images/readme-workflows.webp" alt="Two real Studio examples. A meteor watch answer opens the cited field guide PDF page, and the Nightshift app displays an interactive exposure planner alongside generated code.">
  </picture>
</p>

<a id="turn-your-files-into-a-private-knowledge-base"></a>
### Check answers against your files

Ask questions across PDFs, Word documents, spreadsheets and images. Follow citations to the original passages and PDF pages, keep folders searchable in Private Spaces, collect findings in Working Briefs and generate recurring local report drafts.

[Files and citations](docs/guide/files.md) · [Local report workflows](docs/guide/workflows.md) · [Watch the document demo](docs/images/document-231.gif)

<a id="build-and-test"></a>
<a id="projects"></a>
<a id="take-an-idea-from-conversation-to-working-code"></a>
### Turn an idea into working code

Preview an interactive app beside your conversation, run generated Python inside a Windows AppContainer, turn a calculation into a benchmark or inspect Git changes with Projects.

[Build the Nightshift planner](examples/nightshift/README.md) · [Explore Projects](docs/PROJECTS.md) · [Watch the coding demo](docs/images/nightshift-231.gif)

<a id="coding-tools"></a>
<a id="claude-code-on-your-own-gpu"></a>
<a id="claude-code"></a>
<a id="codex-cli"></a>
<a id="bring-local-ai-to-your-development-tools"></a>
### Power the development tools you already use

Serve your model through OpenAI-compatible **Chat Completions and Responses** or Anthropic-compatible **Messages** APIs. Use **Connect to BenchLM** in Basic or Power mode to connect VS Code, Continue, Claude Code, Codex CLI, OpenCode, Open WebUI and compatible clients with copyable local settings and built-in connection tests.

[Connect a client](docs/GUIDE.md#connect-coding-tools) · [Try OpenCode locally](examples/opencode/README.md) · [Watch the client activity demo](docs/images/codex-231.gif) · [CLI and API reference](docs/GUIDE.md)

Saved local databases are unencrypted. External clients manage their own permissions and network access. [Privacy controls and storage details](docs/guide/privacy.md).

---

<p align="center">
  <strong>Ready to run a model on your PC?</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.1/BenchLM-0.36.1-windows-x64-setup.exe"><img src="https://img.shields.io/badge/Download%20BenchLM-Windows%20x64-2563eb?style=for-the-badge&logo=windows&logoColor=white" height="36" alt="Download BenchLM for Windows x64"></a>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.1/BenchLM-0.36.1-windows-x64.zip">Portable ZIP</a> ·
  <a href="docs/guide/start.md">Setup walkthrough</a> ·
  <a href="docs/guide/start.md#verify-the-windows-download">Verify download</a>
</p>

<a id="for-developers"></a>
## Explore BenchLM

- **Learn** — [User guide](docs/README.md) · [Sample workflows](examples/README.md) · [Model and hardware guide](docs/guide/models.md)
- **Build** — [CLI and API reference](docs/GUIDE.md) · [Build from source](docs/GUIDE.md#quick-start-from-source) · [Projects reference](docs/PROJECTS.md)
- **Investigate** — [Published benchmarks](docs/benchmarks/8-12-gib.md) · [Roadmap and evidence](docs/ROADMAP.md) · [Platform validation](docs/PLATFORM-VALIDATION.md)

*Studio screenshots and recordings show earlier releases with sample data. Interface labels may change, shortened waits are used in recordings, and answers vary by model and task.*

## Support BenchLM

<p align="center">
  BenchLM is independently built and free under the <a href="LICENSE">MIT license</a>.<br>
  Your support helps expand testing to more laptops and affordable GPUs.
</p>

<p align="center">
  <a href="https://buymeacoffee.com/bryanbans"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000" alt="Buy me a coffee"></a>
</p>

<p align="center">
  ⭐ Star BenchLM if the project is useful to you ·
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a>
</p>

<p align="center">
  Sponsorships, hardware partnerships and collaborations ·
  <a href="https://github.com/bryanbans">Bryan Bans on GitHub</a> ·
  <a href="https://www.linkedin.com/in/bryanbans/">LinkedIn</a>
</p>
