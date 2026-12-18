<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="64" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Run bigger AI models on the PC you already own</h1>

<p align="center">
  <strong><a href="#benchmarks">30B model at an 8 GiB VRAM target · Up to 39% faster 12K prompts</a></strong>
</p>

<p align="center">
  BenchLM is a local AI studio and inference workbench for Windows.<br>
  Benchmark real workloads and tune your hardware with full-quality defaults.<br>
  Chat with private files and power your favorite coding tools from your own machine.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20x64-0078d4" alt="Windows x64">
  <img src="https://img.shields.io/badge/inference-offline%20capable-2ea043" alt="Local inference available offline">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT license"></a>
</p>

<h3 align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64-setup.exe">Download for Windows</a> ·
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64.zip">Portable ZIP</a>
</h3>

<p align="center">
  Free and open source · No account · No subscription · No terminal required<br>
  <a href="docs/guide/start.md#verify-the-windows-download">Verify your download (SHA-256)</a><br>
  <a href="#quick-start">Get started</a> · <a href="#hardware">Hardware</a> · <a href="#benchmarks">Benchmarks</a> · <a href="#coding-tools">Coding tools</a> · <a href="docs/README.md">User guide</a>
</p>

![BenchLM's Optimize My PC compares three configurations on an RTX 5070 Ti, showing measured speed, first-token latency, startup time and checks passed.](docs/images/optimize-my-pc.png)

<a id="why-benchlm"></a>
<a id="what-benchlm-does"></a>
<a id="what-you-can-do"></a>
<a id="who-is-benchlm-for"></a>
<a id="a-model-that-fits-your-pc"></a>
<a id="model-fit"></a>
<a id="benchmarks"></a>
<a id="what-can-my-pc-run"></a>
<a id="coding-results"></a>
## A 30B model. An 8 GiB GPU memory budget.

BenchLM brings larger models within reach by placing model layers and mixture-of-experts (MoE) weights across your GPU and system RAM. It finds room for the model you want to run using the memory you actually have.

In [v0.36.0](https://github.com/bryanbans/BenchLM/releases/tag/v0.36.0), pinned-memory loading for CUDA MoE models makes long prompts process up to **39% faster** when sufficient system RAM is available. Here is the measured short-prompt generation speed and 12K-token prompt processing (prefill) speed.

| VRAM budget | Generation | 12K prefill | Prefill gain |
| --- | ---: | ---: | ---: |
| 8 GiB | 44.0 tok/s | 3,670 tok/s | **+34%** |
| 12 GiB | 47.1 tok/s | 3,826 tok/s | **+39%** |
| Full 16 GiB card | 84.6 tok/s | 5,142 tok/s | **+20%** |

*Measured with Qwen3 30B-A3B Q4_K_M (17.28 GiB file), an RTX 5070 Ti, Ryzen 7 7800X3D, 63 GiB system RAM, 16K context and FP16 KV cache. The 8 and 12 GiB figures are software budgets on that card. Prefill improvements compare pinned and memory-mapped loading at the same placement. Generation differences were within run-to-run variation.* [Full measurements and caveats](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360).

BenchLM checks the work as well as the speed. In the earlier matched coding benchmarks, the 30B model passed both tool-call checks, completed a multi-file refactor and correctly retrieved identifiers from a 12K-token prompt at both budgets. It passed two of three coding tasks per budget. The 8 GiB run used 7.15 GiB of additional GPU memory, with a system-wide peak of 8.27 GiB.

*Physical 8 and 12 GiB cards remain to be tested.* [Coding results, memory peaks and raw reports](docs/benchmarks/8-12-gib.md).

<a id="benchmark-your-own-pc"></a>
<a id="compare-a-tuning-preset-with-your-baseline"></a>
<a id="track-performance-across-sessions"></a>
<a id="make-the-setup-your-own"></a>
## Find your PC's sweet spot

BenchLM makes performance something you can see, test and improve. Run a baseline, compare settings, and keep the verified configuration that works best for your hardware and workload.

- **Benchmark My PC** measures generation speed, time to first token, loading, memory use and answer checks. Track changes over time.
- **Optimize My PC** tests configurations on your machine and saves passing presets for faster replies, balance or more context and precision.
- **Make a benchmark** converts your own coding problems or document questions into repeatable checks. Test whether your model can do the work you need.

[Benchmark and tune your setup](docs/guide/models.md#benchmark-and-tune-your-pc) · [Sustained tests and history](docs/guide/models.md#sustained-tests-and-history) · [Reproduce the published benchmarks](docs/GUIDE.md#matched-hardware-benchmarks)

<a id="full-quality"></a>
<a id="full-quality-with-every-setting-shown"></a>
## Your model. Your quality settings.

**Quality (lossless)** is the default. BenchLM preserves the precision of your chosen model weights, uses an FP16 KV cache, runs every layer and expert, honors your app's sampling settings, and leaves model reasoning unrestricted within the request's limits.

Open **Model settings** in Studio or run `benchlm-cli status` to see every effective engine setting and its impact on quality. Choose Balanced (Q8_0 cache), Max Speed (Q4_0 cache) or a reasoning limit when you want those trade-offs. Compare profiles on coding and tool-call tests before switching.

The new pinned-memory loader produced identical 300-token answers to three temperature-zero prompts at the 12 GiB budget. A new 0.9 GiB GPU memory margin for MoE models also prevented Windows shared-memory spills during the measured launches. Earlier spills made prompt processing up to 20 times slower.

[Performance profiles and effective settings](docs/GUIDE.md#performance-profiles) · [v0.36.0 optimization evidence](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360)

<a id="hardware"></a>
<a id="your-own-models"></a>
<a id="models"></a>
<a id="will-it-run-on-my-pc"></a>
## Bring your hardware and your models

**Already downloaded a GGUF?** Open it in place, from any folder. Split files, newer tensor formats including NVFP4, and vision models are supported subject to engine compatibility. Your original model files stay yours.

**Looking for your next model?** Get hardware-aware recommendations from the built-in catalog or explore Hugging Face. Compare quality, download size and estimated memory before committing disk space. Downloads are pinned to repository revisions and retain license and checksum information.

| Available hardware | Where to start |
| --- | --- |
| CPU-only PC with around 4 GiB free RAM | A small 1.5B chat or coding model |
| 8 GiB or more free RAM | Explore 3B or 7B models |
| Dedicated GPU | Let BenchLM measure acceleration and plan GPU/RAM placement |

Windows x64 is required and a dedicated GPU is optional. BenchLM supports NVIDIA CUDA, CPU and Vulkan (including AMD and Intel graphics). Native AMD HIP is experimental, with physical discrete AMD validation still pending. Actual performance depends on available memory, the model and context size.

[Choose a model and check your hardware](docs/guide/models.md) · [Open your own GGUF](docs/GUIDE.md#open-your-own-gguf) · [Acceleration check](docs/GUIDE.md#acceleration-check)

<a id="document-analysis"></a>
<a id="chat-with-your-documents-completely-offline"></a>
<a id="evidence-based-answers"></a>
<a id="living-knowledge-base"></a>
<a id="private-memory"></a>
<a id="automated-ai-workflows"></a>
<a id="follow-an-answer-back-to-the-source"></a>
## Put local AI to work

### Turn your files into a private knowledge base

Bring PDFs, Word documents, spreadsheets and images into Studio. Ask questions across your files, follow citations to the original passages and inspect the source PDF page. Keep regularly updated folders searchable in Private Spaces, collect findings in Working Briefs, and generate recurring local report drafts with Workflows.

![A local model answers a question about a meteor watch in Studio and opens the cited page of the original field guide.](docs/images/document-231.gif)

[Work with files and citations](docs/guide/files.md) · [Automate local reports](docs/guide/workflows.md)

<a id="build-and-test"></a>
<a id="projects"></a>
<a id="take-an-idea-from-conversation-to-working-code"></a>
### Turn an idea into working code

Watch an interactive app come to life beside your conversation. Run generated Python inside a Windows AppContainer, turn a calculation into a repeatable test or inspect changes across a Git repository with Projects.

![The Nightshift photography planner updates its interactive preview as the exposure time changes.](docs/images/nightshift-231.gif)

[Build the Nightshift camera planner](examples/nightshift/README.md) · [Explore Projects and code review](docs/PROJECTS.md)

<a id="coding-tools"></a>
<a id="claude-code-on-your-own-gpu"></a>
<a id="claude-code"></a>
<a id="codex-cli"></a>
<a id="bring-local-ai-to-your-development-tools"></a>
### Power the development tools you already use

Serve a model through OpenAI-compatible **Chat Completions and Responses** or Anthropic-compatible **Messages** APIs. Connect VS Code, Continue, Claude Code, Codex CLI, OpenCode, Open WebUI and compatible clients. BenchLM provides copyable local settings and lets you test the connection.

![BenchLM shows a Codex CLI request through its local Responses API, including model and request details.](docs/images/codex-231.gif)

[Connect a coding tool](docs/GUIDE.md#connect-coding-tools) · [Try OpenCode locally](examples/opencode/README.md) · [Terminal and CLI](docs/guide/tools.md)

<a id="monitor"></a>
<a id="live-monitor"></a>
<a id="model-routing"></a>
<a id="terminal-workspace"></a>
<a id="see-what-your-pc-is-doing"></a>
<a id="plan-before-you-send"></a>
<a id="basic-or-power"></a>
## A real control room for power users

Switch from Basic to Power on demand for deeper visibility and control. Bring your own models, change context or GPU reserves, inspect the actual engine settings, or run BenchLM from the standalone CLI.

- **Live telemetry** shows CPU load, dedicated and shared GPU memory, RAM, temperature, power, context use and generation speed, with actionable warnings.
- **Parallel inference** gives each running request a full context window when the model and caches fit on the GPU. Manage a fair request queue, cancel requests individually and clear idle prompt caches.
- **Hardware-aware routing** can choose between installed models for different tasks. Preview context use and estimated image tokens before sending.
- **API administration** exposes request and monitoring endpoints for local automation, alongside the standalone CLI for launching, inspecting and benchmarking models.

Two concurrent 400-token replies on an RTX 5070 Ti with a 7B model completed in 2.78 seconds, compared with 2.67–2.69 seconds for one reply alone. Each request had its own 8K context.

<details>
<summary>See the live resource monitor</summary>

![Live CPU, GPU memory, temperature, power and context monitoring with 10-minute history charts.](docs/images/monitor-300.png)

</details>

[Monitor and logs](docs/GUIDE.md#live-resource-monitor) · [Parallel inference and administration](docs/GUIDE.md#parallel-requests) · [Context planner](docs/GUIDE.md#plan-for-a-specific-request) · [Parallel inference measurements](docs/ROADMAP-EVIDENCE.md#parallel-requests-in-v0310)

<a id="smart-secure-safe"></a>
<a id="safe-updates"></a>
<a id="choose-what-stays-private"></a>
<a id="update-without-losing-a-working-setup"></a>
## Keep control of your data and your setup

- **Offline Lock** blocks BenchLM's remote connections once your engine and models are installed. Chat, inference and local file analysis can work offline.
- **Private Session** keeps new chat messages out of saved history. Python execution in Studio uses Windows AppContainer isolation.
- **Verified, optional updates** for the installed app check a signed checksum and test the new desktop's startup before switching installations. The previous app version remains available from Start.
- **Benchmark after updates.** v0.36.0 can compare the same setup before and after an app or engine change, highlighting slowdowns and changes in answer checks. Use Studio or `benchlm-cli update-check`.

Saved local databases are unencrypted. External clients manage their own permissions and networking. The previous-version shortcut restores the earlier app against your existing data, and engine rollback remains on the roadmap.

[Privacy controls](docs/guide/privacy.md) · [Verified updates and recovery](docs/guide/start.md#upgrade-or-uninstall) · [Roadmap](docs/ROADMAP.md)

<a id="quick-start"></a>
<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>
<a id="see-it-in-action"></a>
<a id="get-started-on-windows"></a>
## Start your first local session

1. **[Download the Windows x64 installer](https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64-setup.exe)** or [portable ZIP](https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64.zip). [Verify your download](docs/guide/start.md#verify-the-windows-download) before opening it. The installer is unsigned, so Windows may display an unknown-publisher warning.
2. Choose **Install and open** in the installer, or launch **BenchLM.exe** from the extracted ZIP. Pick chat, coding or images and let the wizard recommend a model.
3. Select **Save and open chat**. You're ready to start a conversation or measure your first benchmark.

![The setup wizard recommends a model, tests a local reply and opens Studio for a first conversation.](docs/images/setup-240.gif)

The initial engine and model downloads need a connection. The Windows package includes Python, and the desktop setup needs no terminal commands.

[Complete setup walkthrough](docs/guide/start.md) · [Troubleshooting](docs/guide/help.md)

<a id="for-developers"></a>
## Explore BenchLM

| Learn | Build | Investigate |
| --- | --- | --- |
| [User guide](docs/README.md) | [CLI and API reference](docs/GUIDE.md) | [Published benchmarks](docs/benchmarks/8-12-gib.md) |
| [Sample files and workflows](examples/README.md) | [Build from source](docs/GUIDE.md#quick-start-from-source) | [Roadmap and evidence](docs/ROADMAP.md) |
| [Model and hardware guide](docs/guide/models.md) | [Projects reference](docs/PROJECTS.md) | [Platform validation](docs/PLATFORM-VALIDATION.md) |

<sub>The images and demos show earlier Studio versions (v0.23.1–v0.30.0) with sample data and shortened waits in the recordings. Interface labels may change, and answers vary by model and task.</sub>

## Support BenchLM

BenchLM is free, MIT-licensed and independently built. Your support helps expand testing to more laptops and affordable GPUs.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000)](https://buymeacoffee.com/bryanbans)

**Sponsorships, hardware partnerships and collaborations** · [Bryan Bans on GitHub](https://github.com/bryanbans) · [LinkedIn](https://www.linkedin.com/in/bryanbans/)

<p align="center">
  ⭐ Star the repo if BenchLM is useful to you &nbsp;·&nbsp;
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>
