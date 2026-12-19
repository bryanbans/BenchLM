<h1 align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-hero-mobile.png">
    <img src="docs/images/readme-hero.png" alt="Vulcaris — Local AI, from first chat to full control. Guided setup without a terminal and model recommendations that fit your PC. Full-quality defaults, benchmarks and fine-grained control for power users. Chat privately, work with files, write code and connect your tools on Windows. The Studio home screen shows how to begin a task or compare settings.">
  </picture>
</h1>

<p align="center">
  <strong>Private AI for your work, on your Windows PC</strong><br>
  Check answers against your documents, build software and measure how well each model works on your hardware.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.0/Vulcaris-0.42.0-windows-x64-setup.exe"><img src="https://img.shields.io/badge/Download%20Vulcaris-Windows%20x64-A84319?style=for-the-badge&logo=windows&logoColor=white" height="36" alt="Download Vulcaris for Windows x64"></a>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.0/Vulcaris-0.42.0-windows-x64.zip">Portable ZIP</a> ·
  <a href="https://github.com/bryanbans/Vulcaris/releases/tag/v0.42.0">v0.42.0 release notes</a> ·
  <a href="docs/guide/start.md#verify-the-windows-download">Verify download</a> ·
  <a href="docs/CODE-SIGNING.md">Code signing policy</a>
</p>

<p align="center">
  Free and open source (MIT) · Works offline after setup · No account, subscription or terminal required<br>
  Windows may show an unknown publisher warning. <a href="docs/guide/start.md#verify-the-windows-download">Check the unsigned download</a> before opening it.
</p>

<p align="center">
  <a href="#quick-start">Get started</a> · <a href="#basic-or-power">Basic &amp; Power</a> · <a href="#hardware">Models</a> · <a href="#full-quality">Quality</a> · <a href="#benchmarks">Performance</a> · <a href="#coding-tools">Coding tools</a> · <a href="docs/README.md">User guide</a>
</p>

**Trying Vulcaris for the first time?** [Try a question with a checkable answer](docs/guide/start.md#try-a-question-you-can-check) and [tell us where you got stuck](https://github.com/bryanbans/Vulcaris/issues/new?template=first-run.yml). Reports from laptops, integrated graphics and smaller GPUs are especially useful. GitHub issues are public.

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

Choose what you want to do, and Vulcaris guides you through the rest. The setup wizard checks your PC, installs or reuses the software that runs your model (the inference engine) with your approval, recommends a model for chat, coding or images, and lets you test a local reply before opening Studio.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-setup-mobile.webp">
    <img src="docs/images/readme-setup.webp" alt="The setup wizard checks available memory and lets you choose chat, coding or images. The model card shows estimated fit and download size.">
  </picture>
</p>

1. [Download the Windows x64 installer](https://github.com/bryanbans/Vulcaris/releases/download/v0.42.0/Vulcaris-0.42.0-windows-x64-setup.exe) or [portable ZIP](https://github.com/bryanbans/Vulcaris/releases/download/v0.42.0/Vulcaris-0.42.0-windows-x64.zip) and [verify your download](docs/guide/start.md#verify-the-windows-download).
2. Choose your task, review the engine and model, and approve the downloads you need.
3. Test your model and open a chat, or start your first benchmark.

**Upgrading from BenchLM?** [Run the installer once manually](docs/guide/start.md#upgrade-or-uninstall) to keep using your existing profile.

The package includes Python. Initial engine and model downloads require a connection. The installer is unsigned, so Windows may display an unknown-publisher warning.

[Setup walkthrough](docs/guide/start.md) · [Watch the guided setup](docs/images/setup-240.gif) · [Troubleshooting](docs/guide/help.md)

<a id="basic-or-power"></a>
### Basic and Power — one workspace, two levels of control

- **Basic** is the default, focused workspace for guided model recommendations, everyday chat, working with files and writing code.
- **Power** reveals manual GPU, memory and context controls, live hardware monitoring, API activity and runtime logs, custom task benchmarks, Git review and external-agent tools.

Automatic model routing, **Benchmark My PC**, **Optimize My PC**, performance profiles and **Connect to Vulcaris** work in both modes. Use the **Basic / Power** selector in the Studio header whenever you want more or fewer controls. Your models and conversations stay in place.

<a id="hardware"></a>
<a id="models"></a>
<a id="will-it-run-on-my-pc"></a>
<a id="a-model-that-fits-your-pc"></a>
<a id="model-fit"></a>
<a id="bring-your-hardware-and-your-models"></a>
## Get a model that fits your PC

Know what your PC can handle before you spend time downloading a model. Vulcaris checks your **available graphics memory (VRAM), system RAM and disk space**, then recommends a model and size for your task. You can review how much memory it will need and how much text it can work with at once (context), or explore more models on Hugging Face.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-models-mobile.webp">
    <img src="docs/images/readme-models.webp" alt="Studio lists model sizes and estimated fit. The GGUF dialog accepts a local file and an optional vision projector.">
  </picture>
</p>

You can start on a Windows x64 PC without a dedicated graphics card. As a starting estimate for a 4,096-token context window (tokens are pieces of text), try a small 1.5-billion-parameter (1.5B) model with around 4 GiB of free RAM, or explore 3B and 7B options with 8 GiB or more. If you have a dedicated GPU, Vulcaris can check its acceleration and plan how to use its memory alongside your RAM.

Use your CPU, NVIDIA CUDA or Vulkan acceleration for compatible graphics cards, including AMD and Intel graphics. Native AMD HIP remains experimental, with physical discrete AMD validation pending.

<a id="your-own-models"></a>
<a id="use-the-gguf-files-you-already-own"></a>
### Use the model files you've already downloaded

Keep your existing GGUF model files wherever you store them. **No copying, converting, repacking or surprise downloads.** You can open compatible split files, vision models and newer tensor formats such as NVFP4 through the engine.

When you download from the catalog, you can see exactly which version of the model you have and its recorded license. Vulcaris pins downloads to repository revisions, verifies file size and SHA-256 checksums, and cleans up its stale temporary extraction folders at startup and uninstall.

[Choose a model and check your hardware](docs/guide/models.md) · [Open your own GGUF](docs/GUIDE.md#open-your-own-gguf) · [Check acceleration](docs/GUIDE.md#acceleration-check)

<a id="full-quality"></a>
<a id="full-quality-with-every-setting-shown"></a>
<a id="your-model-your-quality-settings"></a>
<a id="full-model-quality-comes-first"></a>
<a id="full-quality-by-default-every-setting-explained"></a>
## Full quality by default. No hidden quality cuts.

Whether you chose a recommendation or brought your own model, **Quality (lossless)** preserves its published weights, keeps the model's working memory at FP16 precision (the KV cache), and leaves reasoning unrestricted within your request's limits.

**Vulcaris never uses hidden quality cuts to gain speed.** It won't skip experts or layers, silently lower cache precision, override the sampling settings sent by your app, or cut reasoning and replies short to report faster results. Prompts that exceed the context window are rejected.

You can see exactly how your model runs. Open **Model settings** in Studio or run `vulcaris-cli status` to inspect every effective setting, including the actual runtime command in the CLI. Each is marked **Full quality**, **Wording may vary**, **Reduced precision** or **Can change answers**.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-quality-mobile.webp">
    <img src="docs/images/readme-quality.webp" alt="Four actual quality labels. Full quality: placement, flash attention and context size. Wording may vary: parallel requests and prompt-cache reuse. Reduced precision: Q8_0 or Q4_0 KV cache. Can change answers: reasoning turned off or capped.">
  </picture>
</p>

You can opt into a smaller cache with Balanced (Q8_0) or Max Speed (Q4_0), or set a reasoning limit. Vulcaris labels the quality impact and lets you compare coding and tool-call pass rates alongside speed before switching.

[Quality guarantees and evidence](docs/ROADMAP-EVIDENCE.md#settings-in-effect-in-v0340) · [Performance profiles](docs/GUIDE.md#performance-profiles) · [Every effective setting](docs/GUIDE.md#see-every-setting-in-effect) · [Compare profiles on your PC](docs/GUIDE.md#compare-profiles-on-your-machine)

<a id="benchmarks"></a>
<a id="what-can-my-pc-run"></a>
<a id="coding-results"></a>
<a id="a-30b-model-an-8-gib-gpu-memory-budget"></a>
<a id="run-bigger-models-within-your-memory-budget"></a>
<a id="run-a-30b-model-at-816-gib-vram-targets"></a>
## Run larger AI models with the memory you already have

When a large model exceeds your graphics card's memory, Vulcaris can share the work between your GPU and CPU. For supported mixture-of-experts (MoE) models, it places expert weights across graphics memory and system RAM and keeps attention on the GPU when applicable.

For long documents and code, you can also benefit from faster input processing. Introduced in [v0.36.0](https://github.com/bryanbans/Vulcaris/releases/tag/v0.36.0), pinned (page-locked) RAM loading keeps experts in memory the GPU can access efficiently on CUDA when sufficient RAM is free.

In published tests with Qwen3 30B-A3B, a 30-billion-parameter model, Vulcaris generated roughly **42–47 tokens/s** while planning around 8 or 12 GiB of graphics memory on a 16 GiB card. Pinned loading processed 12,000-token prompts (prefill) at up to **39% more tokens per second**.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-performance-mobile.webp">
    <img src="docs/images/readme-performance.webp" alt="Qwen3 30B-A3B 12K prompt processing improved from 2,741 to 3,670 tokens/s at 8 GiB (+34%), from 2,744 to 3,826 at 12 GiB (+39%), and from 4,288 to 5,142 on the full 16 GiB card (+20%). Short-prompt generation after pinned loading was 44.0, 47.1 and 84.6 tokens/s respectively.">
  </picture>
</p>

Pinned loading preserves the model weights. In tests, it produced identical 300-token answers to three temperature-zero prompts at the 12 GiB budget. Vulcaris also reserves 0.9 GiB of graphics memory for MoE models to help prevent Windows moving GPU allocations into slower shared system memory. The margin prevented spills in the measured launches. Earlier spills made prompt processing up to 20 times slower.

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
<a id="see-your-hardware-working-in-real-time"></a>
## See what's happening while your model runs

If a reply is slow, see how fast your model reads its input and writes its answer, how busy your CPU and GPU are, and whether memory, temperature or queued requests need attention.

Select [Power mode](#basic-or-power) in the Studio header, then open **Monitor & Logs** under **Power tools**. Live metrics include dedicated and shared GPU memory, system RAM, power and context use. Actionable warnings help you respond to low memory, shared-memory spills or excessive temperature. The monitor distinguishes experts deliberately loaded into pinned RAM from warning signs of a spill.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-controls-mobile.webp">
    <img src="docs/images/readme-controls.webp" alt="Live resource charts and a recorded Codex CLI API request. Two concurrent 400-token replies with a 7B model took 2.78 seconds versus 2.67–2.69 seconds for one on an RTX 5070 Ti, with separate 8K contexts.">
  </picture>
</p>

When you're serving several chats or coding tools, Vulcaris can handle parallel requests with full context for each running request when the model and caches fit on the GPU. You can cancel individual requests, clear idle caches and preview how much context a message and its images will need before sending. Hardware-aware model routing, the standalone CLI and local administration APIs give you further control.

[Live monitoring](docs/GUIDE.md#live-resource-monitor) · [Memory warning evidence](docs/ROADMAP-EVIDENCE.md#spill-warnings-in-v0361) · [Parallel requests](docs/GUIDE.md#parallel-requests) · [Context planner](docs/GUIDE.md#plan-for-a-specific-request) · [Measured concurrency results](docs/ROADMAP-EVIDENCE.md#parallel-requests-in-v0310)

<a id="benchmark-your-own-pc"></a>
<a id="compare-a-tuning-preset-with-your-baseline"></a>
<a id="track-performance-across-sessions"></a>
<a id="make-the-setup-your-own"></a>
<a id="find-your-pcs-sweet-spot"></a>
<a id="benchmarks-that-measure-speed-and-completed-work"></a>
## Find faster settings you can verify

See what actually works well on your PC. **Benchmark My PC** measures your starting performance, **Optimize My PC** tries alternative settings, and **Compare profiles** measures how quickly the model answers and how many coding and tool-call checks pass using the same model and context. You can turn your own tasks into repeatable benchmarks, track results over time and restore verified presets.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-tuning-mobile.webp">
    <img src="docs/images/readme-tuning.webp" alt="Vulcaris Studio benchmark history compares two local runs with speed, first-token latency, startup, RAM, VRAM and answer check results.">
  </picture>
</p>

In the matched 30B coding study, the model passed both tool-call checks, completed a multi-file refactor, and correctly retrieved identifiers from a 12K-token prompt at both GPU budgets. It passed two of three coding tasks per budget. The 8 GiB coding run added 7.15 GiB of GPU memory (8.27 GiB system-wide peak).

[Benchmark and tune your PC](docs/guide/models.md#benchmark-and-tune-your-pc) · [Compare profiles](docs/GUIDE.md#compare-profiles-on-your-machine) · [Benchmark history](docs/guide/models.md#sustained-tests-and-history) · [Coding results and raw reports](docs/benchmarks/8-12-gib.md) · [Reproduce the hardware study](docs/GUIDE.md#matched-hardware-benchmarks)

<a id="safe-updates"></a>
<a id="update-without-losing-a-working-setup"></a>
## Update a working setup with confidence

Keep a setup that works for you and update when you're ready. Vulcaris's optional installed-app updater verifies a signed checksum and tests the new desktop's startup in the background before switching. If you need your previous app, it's one click away in the Start menu.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-updates-mobile.webp">
    <img src="docs/images/readme-updates.webp" alt="Optional installed-app update process checks a signed checksum, confirms the new desktop starts, retains the previous app, and offers a benchmark comparison after an app or engine change.">
  </picture>
</p>

After an update, repeat your last benchmark in Studio or run `vulcaris-cli update-check` to review the comparison. Check how long the first word takes, how fast the rest of the answer arrives and how many answer checks pass.

**Go back if you need to.** Open **Vulcaris (previous version)** from Start to use the earlier app with your existing data. To restore the previous engine separately, choose **Roll back** in **Privacy & network**.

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
<a id="put-private-local-ai-to-work"></a>
## Work privately with your files, code and tools

Once your engine and models are installed, you can work without an internet connection. **Offline Lock** blocks remote connections from Vulcaris. For conversations you prefer to leave unsaved, **Private Session** keeps new chat messages out of saved history.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-workflows-mobile.webp">
    <img src="docs/images/readme-workflows.webp" alt="Two real Studio examples. A meteor watch answer opens the cited field guide PDF page, and the Nightshift app displays an interactive exposure planner alongside generated code.">
  </picture>
</p>

<a id="turn-your-files-into-a-private-knowledge-base"></a>
### Check answers against your files

Ask questions across PDFs, Word documents, spreadsheets and images, and follow cited answers back to the source passages and original PDF pages. Keep folders searchable in Private Spaces, gather findings in Working Briefs and prepare recurring local report drafts as your work evolves.

[Files and citations](docs/guide/files.md) · [Local report workflows](docs/guide/workflows.md) · [Watch the document demo](docs/images/document-231.gif)

<a id="build-and-test"></a>
<a id="projects"></a>
<a id="take-an-idea-from-conversation-to-working-code"></a>
### Turn an idea into working code

Watch an idea become an interactive app beside your conversation. Test generated Python inside an isolated Windows AppContainer, turn a calculation into a benchmark or review changes to your Git repository with Projects.

[Build the Nightshift planner](examples/nightshift/README.md) · [Explore Projects](docs/PROJECTS.md) · [Watch the coding demo](docs/images/nightshift-231.gif)

<a id="coding-tools"></a>
<a id="claude-code-on-your-own-gpu"></a>
<a id="claude-code"></a>
<a id="codex-cli"></a>
<a id="bring-local-ai-to-your-development-tools"></a>
### Power the development tools you already use

Use your local model in the editor or coding agent you already work with. **Connect to Vulcaris** in Basic or Power mode gives you copyable settings and connection tests for VS Code, Continue, Claude Code, Codex CLI, OpenCode, Open WebUI and compatible clients. Your model is served through OpenAI-compatible **Chat Completions and Responses** or Anthropic-compatible **Messages** APIs.

[Connect a client](docs/GUIDE.md#connect-coding-tools) · [Try OpenCode locally](examples/opencode/README.md) · [Watch the client activity demo](docs/images/codex-231.gif) · [CLI and API reference](docs/GUIDE.md)

Saved local databases are unencrypted. External clients manage their own permissions and network access. [Privacy controls and storage details](docs/guide/privacy.md).

---

<p align="center">
  <strong>Ready to run a model on your PC?</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.0/Vulcaris-0.42.0-windows-x64-setup.exe"><img src="https://img.shields.io/badge/Download%20Vulcaris-Windows%20x64-A84319?style=for-the-badge&logo=windows&logoColor=white" height="36" alt="Download Vulcaris for Windows x64"></a>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.0/Vulcaris-0.42.0-windows-x64.zip">Portable ZIP</a> ·
  <a href="docs/guide/start.md">Setup walkthrough</a> ·
  <a href="docs/guide/start.md#verify-the-windows-download">Verify download</a> ·
  <a href="docs/CODE-SIGNING.md">Code signing policy</a>
</p>

<a id="for-developers"></a>
## Explore Vulcaris

- **Learn** — [User guide](docs/README.md) · [Sample workflows](examples/README.md) · [Model and hardware guide](docs/guide/models.md)
- **Build** — [CLI and API reference](docs/GUIDE.md) · [Build from source](docs/GUIDE.md#quick-start-from-source) · [Projects reference](docs/PROJECTS.md)
- **Investigate** — [Published benchmarks](docs/benchmarks/8-12-gib.md) · [Roadmap and evidence](docs/ROADMAP.md) · [Platform validation](docs/PLATFORM-VALIDATION.md)

*Vulcaris was formerly BenchLM. Some screenshots, recordings and benchmark reports retain the earlier name and interface. Interface labels may change, shortened waits are used in recordings, and answers vary by model and task.*

## Support Vulcaris

<p align="center">
  Vulcaris is independently built and free under the <a href="LICENSE">MIT license</a>.<br>
  Your support helps expand testing to more laptops and affordable GPUs.
</p>

<p align="center">
  <a href="https://buymeacoffee.com/bryanbans"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000" alt="Buy me a coffee"></a>
</p>

<p align="center">
  ⭐ Star Vulcaris if the project is useful to you ·
  <a href="https://github.com/bryanbans/Vulcaris/issues/new">Suggest a feature or report an issue</a>
</p>

<p align="center">
  Sponsorships, hardware partnerships and collaborations ·
  <a href="https://github.com/bryanbans">Bryan Bans on GitHub</a> ·
  <a href="https://www.linkedin.com/in/bryanbans/">LinkedIn</a>
</p>
