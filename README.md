<h1 align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-hero-mobile.png">
    <img src="docs/images/readme-hero.png" alt="BenchLM — Run bigger AI models. Qwen3 30B tested at an 8 GiB software VRAM target and 39% faster 12K prompt prefill at a 12 GiB target on a 16 GiB RTX 5070 Ti. The Optimize My PC screen shows measured configuration comparisons.">
  </picture>
</h1>

<p align="center">
  <strong>Local AI studio and inference workbench for Windows x64</strong><br>
  Benchmark and tune your hardware. Chat with private files. Connect your favorite coding tools.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64-setup.exe"><img src="https://img.shields.io/badge/Download%20BenchLM-Windows%20x64-2563eb?style=for-the-badge&logo=windows&logoColor=white" height="36" alt="Download BenchLM for Windows x64"></a>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64.zip">Portable ZIP</a> ·
  <a href="https://github.com/bryanbans/BenchLM/releases/tag/v0.36.0">v0.36.0 release notes</a> ·
  <a href="docs/guide/start.md#verify-the-windows-download">Verify download</a>
</p>

<p align="center">
  Free and open source (MIT) · Works offline · No account, subscription or terminal required
</p>

<p align="center">
  <a href="#quick-start">Get started</a> · <a href="#hardware">Hardware</a> · <a href="#benchmarks">Benchmarks</a> · <a href="#coding-tools">Coding tools</a> · <a href="docs/README.md">User guide</a>
</p>

<a id="why-benchlm"></a>
<a id="what-benchlm-does"></a>
<a id="what-you-can-do"></a>
<a id="who-is-benchlm-for"></a>
<a id="a-model-that-fits-your-pc"></a>
<a id="model-fit"></a>
<a id="benchmarks"></a>
<a id="what-can-my-pc-run"></a>
<a id="coding-results"></a>
<a id="a-30b-model-an-8-gib-gpu-memory-budget"></a>
## Run bigger models within your memory budget

BenchLM places model layers and mixture-of-experts (MoE) weights across your GPU and system RAM. In [v0.36.0](https://github.com/bryanbans/BenchLM/releases/tag/v0.36.0), pinned-memory loading for CUDA MoE models speeds up long prompts when enough system RAM is available.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-performance-mobile.webp">
    <img src="docs/images/readme-performance.webp" alt="Qwen3 30B-A3B 12K prompt processing improved from 2,741 to 3,670 tokens/s at 8 GiB (+34%), from 2,744 to 3,826 at 12 GiB (+39%), and from 4,288 to 5,142 on the full 16 GiB card (+20%). Short-prompt generation after pinned loading was 44.0, 47.1 and 84.6 tokens/s respectively.">
  </picture>
</p>

*All three configurations used one RTX 5070 Ti with 16 GiB VRAM. The 8 and 12 GiB figures are software budgets on that card, and physical 8 and 12 GiB cards remain to be tested.* [Full measurements and caveats](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360).

**BenchLM measures completed work, too.** In earlier matched coding benchmarks, the 30B model passed both tool-call checks, completed a multi-file refactor, and correctly retrieved identifiers from a 12K-token prompt at both budgets. It passed two of three coding tasks per budget. The 8 GiB coding run added 7.15 GiB of GPU memory (8.27 GiB system-wide peak). [Coding results and raw reports](docs/benchmarks/8-12-gib.md).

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

<a id="benchmark-your-own-pc"></a>
<a id="compare-a-tuning-preset-with-your-baseline"></a>
<a id="track-performance-across-sessions"></a>
<a id="make-the-setup-your-own"></a>
## Find your PC's sweet spot

Run a baseline with **Benchmark My PC**, test configurations in **Optimize My PC**, or turn one of your own tasks into a repeatable benchmark. Save the passing settings and revisit their performance over time.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-tuning-mobile.webp">
    <img src="docs/images/readme-tuning.webp" alt="BenchLM Studio benchmark history compares two local runs with speed, first-token latency, startup, RAM, VRAM and answer check results.">
  </picture>
</p>

<a id="full-quality"></a>
<a id="full-quality-with-every-setting-shown"></a>
<a id="your-model-your-quality-settings"></a>
### Full model quality comes first

**Quality (lossless)** is the default. BenchLM preserves your chosen model weights, runs every expert and layer, uses an FP16 KV cache, honors API sampling settings and leaves reasoning unrestricted within request limits.

Choose Balanced (Q8_0 cache), Max Speed (Q4_0 cache) or a reasoning limit when you want to test those trade-offs. Studio and `benchlm-cli status` show the effective settings and their quality impact.

The v0.36.0 pinned loader produced identical 300-token answers to three temperature-zero prompts at the 12 GiB budget. A new 0.9 GiB MoE GPU margin also prevented Windows shared-memory spills in measured launches. Earlier spills made prefill up to 20 times slower.

[Benchmark and tune your PC](docs/guide/models.md#benchmark-and-tune-your-pc) · [All performance profiles](docs/GUIDE.md#performance-profiles) · [Repeat the hardware study](docs/GUIDE.md#matched-hardware-benchmarks) · [Benchmark history](docs/guide/models.md#sustained-tests-and-history)

<a id="hardware"></a>
<a id="your-own-models"></a>
<a id="models"></a>
<a id="will-it-run-on-my-pc"></a>
## Bring your hardware and your models

**Use the models you already have.** Open a GGUF in place from any folder, including split files, vision models and newer tensor formats such as NVFP4, subject to engine compatibility. BenchLM leaves your original model files intact.

**Find your next model.** Explore the built-in catalog or Hugging Face, compare quality and estimated memory, and download pinned revisions with license and checksum information.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-models-mobile.webp">
    <img src="docs/images/readme-models.webp" alt="Studio recommends a model and estimates memory and storage. The GGUF importer checks file completeness, architecture, quantization, tokenizer, vision projector and memory fit.">
  </picture>
</p>

Windows x64 is required, and a dedicated GPU is optional. As a starting estimate for a 4K context, try a small 1.5B model with around 4 GiB of free RAM, or explore a 3B or 7B model with 8 GiB or more. Dedicated GPUs can use BenchLM's acceleration check and GPU/RAM placement.

NVIDIA CUDA, CPU and Vulkan support are available, including AMD and Intel graphics through Vulkan. Native AMD HIP remains experimental, with physical discrete AMD validation pending.

[Choose a model for your hardware](docs/guide/models.md) · [Open your own GGUF](docs/GUIDE.md#open-your-own-gguf) · [Check acceleration](docs/GUIDE.md#acceleration-check)

<a id="document-analysis"></a>
<a id="chat-with-your-documents-completely-offline"></a>
<a id="evidence-based-answers"></a>
<a id="living-knowledge-base"></a>
<a id="private-memory"></a>
<a id="automated-ai-workflows"></a>
<a id="follow-an-answer-back-to-the-source"></a>
## Put local AI to work

Your local model becomes a workspace for research, development, and repeatable tasks.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-workflows-mobile.webp">
    <img src="docs/images/readme-workflows.webp" alt="Two real Studio examples. A meteor watch answer opens the cited field guide PDF page, and the Nightshift app displays an interactive exposure planner alongside generated code.">
  </picture>
</p>

### Turn your files into a private knowledge base

Ask questions across PDFs, Word documents, spreadsheets and images. Follow citations to their source, keep folders searchable in Private Spaces, capture findings in Working Briefs and generate recurring local report drafts.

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
<a id="monitor"></a>
<a id="live-monitor"></a>
<a id="model-routing"></a>
<a id="terminal-workspace"></a>
<a id="see-what-your-pc-is-doing"></a>
<a id="plan-before-you-send"></a>
<a id="basic-or-power"></a>
<a id="a-real-control-room-for-power-users"></a>
## Power the development tools you already use

Serve your local model through OpenAI-compatible **Chat Completions and Responses** or Anthropic-compatible **Messages** APIs. Connect VS Code, Continue, Claude Code, Codex CLI, OpenCode, Open WebUI and compatible clients using copyable local settings and built-in connection tests.

[Connect a client](docs/GUIDE.md#connect-coding-tools) · [Try OpenCode locally](examples/opencode/README.md) · [Watch the client activity demo](docs/images/codex-231.gif)

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-controls-mobile.webp">
    <img src="docs/images/readme-controls.webp" alt="Live resource charts and a recorded Codex CLI API request. Two concurrent 400-token replies with a 7B model took 2.78 seconds versus 2.67–2.69 seconds for one on an RTX 5070 Ti, with separate 8K contexts.">
  </picture>
</p>

**Power mode puts you in control.**

- **Live monitoring** of CPU, dedicated and shared GPU memory, RAM, temperature, power, context and inference speed.
- **Parallel requests** with full context per request when the model and caches fit on the GPU, a fair queue, individual cancellation and idle cache control.
- **Hardware-aware routing and context planning** across installed models, including estimated image tokens before sending.
- **Local administration and standalone CLI** for inspecting, launching and benchmarking models, monitoring and managing requests.

[Monitor and logs](docs/GUIDE.md#live-resource-monitor) · [Parallel requests](docs/GUIDE.md#parallel-requests) · [Context planner](docs/GUIDE.md#plan-for-a-specific-request) · [CLI and API reference](docs/GUIDE.md)

[See the measured concurrent inference results](docs/ROADMAP-EVIDENCE.md#parallel-requests-in-v0310).

<a id="smart-secure-safe"></a>
<a id="safe-updates"></a>
<a id="choose-what-stays-private"></a>
<a id="update-without-losing-a-working-setup"></a>
## Keep control of your data and your setup

**Offline Lock** blocks BenchLM's remote connections once your engine and models are installed. **Private Session** keeps new chat messages out of saved history. Studio can run generated Python inside a Windows AppContainer.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-updates-mobile.webp">
    <img src="docs/images/readme-updates.webp" alt="Optional installed-app update process checks a signed checksum, confirms the new desktop starts, retains the previous app, and offers a benchmark comparison after an app or engine change.">
  </picture>
</p>

BenchLM's optional installed-app updates verify a signed checksum and test startup before switching. The previous desktop version remains accessible from Start. In v0.36.0, Studio and `benchlm-cli update-check` can also compare the same benchmark before and after an app or engine change.

Saved local databases are unencrypted. External clients manage their own permissions and network access. The previous-version shortcut opens the earlier app against existing data, and full engine rollback is on the roadmap.

[Privacy controls](docs/guide/privacy.md) · [Verified updates and recovery](docs/guide/start.md#upgrade-or-uninstall) · [Roadmap](docs/ROADMAP.md)

<a id="quick-start"></a>
<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>
<a id="see-it-in-action"></a>
<a id="get-started-on-windows"></a>
## Start your first local session

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-setup-mobile.webp">
    <img src="docs/images/readme-setup.webp" alt="The Studio setup wizard detects hardware, lets the user choose chat, coding or images, and tests a recommended local model before starting a session.">
  </picture>
</p>

1. **Download** the [Windows x64 installer](https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64-setup.exe) or [portable ZIP](https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64.zip) and [verify your download](docs/guide/start.md#verify-the-windows-download).
2. **Choose a model.** Select chat, coding or images in the setup wizard, or open a GGUF you already own.
3. **Start working.** Test the local model, then save your setup and open a chat or run a benchmark.

The package includes Python. Initial engine and model downloads require a connection. The installer is unsigned, so Windows may display an unknown-publisher warning.

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64-setup.exe"><img src="https://img.shields.io/badge/Download%20BenchLM-Windows%20x64-2563eb?style=for-the-badge&logo=windows&logoColor=white" height="36" alt="Download BenchLM for Windows x64"></a>
</p>

<p align="center">
  <a href="docs/guide/start.md">Complete setup walkthrough</a> ·
  <a href="docs/images/setup-240.gif">Watch the setup demo</a> ·
  <a href="docs/guide/help.md">Troubleshooting</a>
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
