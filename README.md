<h1 align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-hero-mobile.png">
    <img src="docs/images/readme-hero.png" alt="Vulcaris — Local AI, from first chat to full control. Guided setup without a terminal and model recommendations that fit your PC. Full-quality defaults, benchmarks and fine-grained control for power users. Chat privately, work with files, write code and connect your tools on Windows. The Studio home screen shows how to begin a task or compare settings.">
  </picture>
</h1>

<p align="center">
  <strong>Private AI for your work, on your Windows PC</strong><br>
  Find a model that fits your PC. Build a working app, check answers against your files and see whether tuning makes your model faster without losing accuracy.
</p>

<p align="center">
  <strong>Windows x64 · Free and open source · No account or terminal required</strong><br>
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/Vulcaris-0.42.1-windows-x64-setup.exe"><strong>Download 0.42.1 for Windows</strong></a> ·
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/Vulcaris-0.42.1-windows-x64.zip">Portable ZIP</a> ·
  <a href="docs/guide/start.md">Setup guide</a> ·
  <a href="CHANGELOG.md">What changed</a> ·
  <a href="https://github.com/bryanbans/Vulcaris/releases/latest">Windows releases</a> ·
  <a href="docs/guide/start.md#verify-the-windows-download">Verify a download</a>
</p>

> **Update recommended.** Version 0.42.1 strengthens access checks for local Studio data. The Windows installer and executables are unsigned, so you may see an unknown-publisher warning. [Verify the download](docs/guide/start.md#verify-the-windows-download) before opening it. Linux and macOS are [engineering previews](docs/PLATFORM-VALIDATION.md).

<p align="center">
  <a href="#quick-start">Get started</a> · <a href="#put-local-ai-to-work">Try the demos</a> · <a href="#basic-or-power">Basic &amp; Power</a> · <a href="#hardware">Models</a> · <a href="#full-quality">Quality</a> · <a href="#benchmarks">Performance</a> · <a href="#coding-tools">Coding tools</a> · <a href="docs/README.md">User guide</a>
</p>

<a id="why-benchlm"></a><a id="what-benchlm-does"></a><a id="what-you-can-do"></a><a id="who-is-benchlm-for"></a><a id="quick-start"></a><a id="guided-workflows"></a><a id="up-and-running-in-3-steps"></a><a id="see-it-in-action"></a><a id="get-started-on-windows"></a><a id="start-your-first-local-session"></a>
## Your first local AI session, with no terminal

1. **Check your PC.** Open the [setup wizard](docs/guide/start.md#setup-wizard) and choose chat, coding or images. Vulcaris checks available memory and storage before suggesting a model.
2. **Choose what to download.** Review the engine and model sizes. If you already have a compatible GGUF file, open it in place. Once the engine and model are installed, you can work offline.
3. **Try a task you can check.** Start the model, open chat and paste these fictional meeting notes.

> Turn these notes into a two-row table with owner, action and deadline. Maya books the telescope by Tuesday. Leo checks the weather on Friday.

<img src="docs/images/studio-first-answer.png" alt="Vulcaris in Basic mode with Offline Lock enabled. The local model assigns Maya the telescope booking by Tuesday and Leo the weather check on Friday.">

*Studio 0.42.1 with Qwen 2.5 Coder 1.5B and Offline Lock enabled. Answers vary by model.*

Did both assignments and deadlines survive? Try the same task after changing a setting. [Benchmark and tune your PC](docs/guide/models.md#benchmark-and-tune-your-pc) to check speed and correctness together.

[Report your first run](https://github.com/bryanbans/Vulcaris/issues/new?template=first-run.yml) · [Troubleshooting](docs/guide/help.md) · [Upgrade or uninstall](docs/guide/start.md#upgrade-or-uninstall)

GitHub reports are public. Review anything you copy from **Send feedback** and remove personal details.

<a id="basic-or-power"></a>
### Basic and Power — one workspace, two levels of control

- **Basic** is the default, focused workspace for guided model recommendations, everyday chat, working with files and writing code.
- **Power** reveals manual GPU, memory and context controls, live hardware monitoring, API activity and runtime logs, custom task benchmarks, Git review and external-agent tools.

Automatic model routing, **Benchmark My PC**, **Optimize My PC**, performance profiles and **Connect to Vulcaris** work in both modes. Use the **Basic / Power** selector in the Studio header whenever you want more or fewer controls. Your models and conversations stay in place.

<a id="smart-secure-safe"></a><a id="choose-what-stays-private"></a><a id="keep-control-of-your-data-and-your-setup"></a><a id="document-analysis"></a><a id="chat-with-your-documents-completely-offline"></a><a id="evidence-based-answers"></a><a id="living-knowledge-base"></a><a id="private-memory"></a><a id="automated-ai-workflows"></a><a id="follow-an-answer-back-to-the-source"></a><a id="put-local-ai-to-work"></a><a id="put-private-local-ai-to-work"></a>
## Put your local model to the test

<a id="build-and-test"></a><a id="projects"></a><a id="take-an-idea-from-conversation-to-working-code"></a>
### Build a camera planner for a meteor shower

Maya booked the telescope. Leo checked the weather. Now you have ten minutes of clear sky. At a minute per exposure, you might expect ten photos. The camera needs two seconds to save each one. **Only nine fit.**

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/nightshift-mobile.webp">
    <img src="docs/images/nightshift.webp" alt="Nightshift camera planner. Shortening the exposure from 60 to 30 to 10 seconds takes the count from 9 to 18 to 50 complete frames in ten minutes.">
  </picture>
</p>

[Open the Nightshift challenge](examples/nightshift/README.md). Give your model the starter and the formula, then choose **Preview** in Chat. Move the slider to **30 seconds**. Do you get **18 frames**? Try **10 seconds** for **50**.

The animation shows the finished sample. The starter supplies the artwork and controls. Qwen 2.5 Coder 7B wrote the four lines of JavaScript that update the display.

[Find the timing bug in Python](examples/nightshift/README.md#review-the-python-version) · [Review code in Projects](docs/PROJECTS.md)

<a id="turn-your-files-into-a-private-knowledge-base"></a>
### It’s 6:30 a.m. The crew is here. Where are the materials?

The order says **RELEASED - COMPLETE**. The crew is still waiting for lumber. In **Chat → Sample files**, choose **Find where a construction business is losing time**. You’ll get a fictional builder’s purchasing policy, dispatch procedure and job-cost workbook.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/ridgeway-mobile.webp">
    <img src="docs/images/ridgeway.webp" alt="Fictional Ridgeway Builders Q3 costs exceeded budget by $42,060, including $31,720 in crew standby and $10,340 in rush fees.">
  </picture>
</p>

**Ask your model**

> What does “RELEASED - COMPLETE” mean to Purchasing and to Field Operations? Cite both rules. Use the second sheet to calculate the Q3 overrun, then propose one check before dispatch.

<details>
<summary><strong>Reveal the handoff gap and check the math</strong></summary>

**Purchasing** marks the order complete when the vendor emails “Order Scheduled / Shipped” (Purchasing SOP, §4.3). **Field Operations** takes that to mean materials are already on site (Job-Start Procedure, page 1, §3.4). Neither step confirms delivery. One fix would be to have the superintendent verify materials on site the day before dispatch.

| Q3 job-cost report | Budget | Actual | Overrun |
| --- | ---: | ---: | ---: |
| Crew standby | $3,000 | $34,720 | $31,720 |
| Rush fees | $1,500 | $11,840 | $10,340 |
| **Total** | **$4,500** | **$46,560** | **$42,060** |

[Inspect the three source files](examples/construction-ops/)

</details>

Open a citation to read the original passage or PDF page. For ongoing work, keep folders searchable in **Private Spaces**, collect findings in **Working Briefs** and [draft recurring reports](docs/guide/workflows.md).

**Trying your own files?** After setup, **Offline Lock** blocks remote connections from Vulcaris. **Private Session** keeps new chat messages out of saved history. Saved local databases are unencrypted. [Files and citations](docs/guide/files.md) · [Privacy and storage](docs/guide/privacy.md)

<a id="hardware"></a><a id="models"></a><a id="will-it-run-on-my-pc"></a><a id="a-model-that-fits-your-pc"></a><a id="model-fit"></a><a id="bring-your-hardware-and-your-models"></a>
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

<a id="your-own-models"></a><a id="use-the-gguf-files-you-already-own"></a>
### Use the model files you've already downloaded

Keep your existing GGUF model files wherever you store them. **No copying, converting, repacking or surprise downloads.** You can open compatible split files, vision models and newer tensor formats such as NVFP4 through the engine.

When you download from the catalog, you can see exactly which version of the model you have and its recorded license. Vulcaris pins downloads to repository revisions, verifies file size and SHA-256 checksums, and cleans up its stale temporary extraction folders at startup and uninstall.

[Choose a model and check your hardware](docs/guide/models.md) · [Open your own GGUF](docs/GUIDE.md#open-your-own-gguf) · [Check acceleration](docs/GUIDE.md#acceleration-check)

<a id="full-quality"></a><a id="full-quality-with-every-setting-shown"></a><a id="your-model-your-quality-settings"></a><a id="full-model-quality-comes-first"></a><a id="full-quality-by-default-every-setting-explained"></a>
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

<a id="benchmarks"></a><a id="what-can-my-pc-run"></a><a id="coding-results"></a><a id="a-30b-model-an-8-gib-gpu-memory-budget"></a><a id="run-bigger-models-within-your-memory-budget"></a><a id="run-a-30b-model-at-816-gib-vram-targets"></a>
## Run larger AI models with the memory you already have

When a large model exceeds your graphics card's memory, Vulcaris can share the work between your GPU and CPU. For supported mixture-of-experts (MoE) models, it places expert weights across graphics memory and system RAM and keeps attention on the GPU when applicable.

For long documents and code, you can also benefit from faster input processing. Introduced in [v0.36.0](https://github.com/bryanbans/Vulcaris/releases/tag/v0.36.0), pinned (page-locked) RAM loading keeps experts in memory the GPU can access efficiently on CUDA when sufficient RAM is free.

On one RTX 5070 Ti with 16 GiB of graphics memory, Qwen3 30B-A3B generated roughly **42–47 tokens/s** with simulated 8 and 12 GiB memory budgets. Pinned loading processed 12,000-token prompts (prefill) at up to **39% more tokens per second**.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-performance-mobile.webp">
    <img src="docs/images/readme-performance.webp" alt="Qwen3 30B-A3B 12K prompt processing improved from 2,741 to 3,670 tokens/s at 8 GiB (+34%), from 2,744 to 3,826 at 12 GiB (+39%), and from 4,288 to 5,142 on the full 16 GiB card (+20%). Short-prompt generation after pinned loading was 44.0, 47.1 and 84.6 tokens/s respectively.">
  </picture>
</p>

Pinned loading preserves the model weights. In tests, it produced identical 300-token answers to three temperature-zero prompts at the 12 GiB budget. Vulcaris also reserves 0.9 GiB of graphics memory for MoE models to help prevent Windows moving GPU allocations into slower shared system memory. The margin prevented spills in the measured launches. Earlier spills made prompt processing up to 20 times slower.

*All three configurations ran on one physical RTX 5070 Ti with 16 GiB VRAM. Physical 8 and 12 GiB cards remain to be tested.* [Full measurements and caveats](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360).

[Exact benchmark values and test conditions](docs/benchmarks/8-12-gib.md#pinned-loading-on-one-16-gib-card)

<a id="monitor"></a><a id="live-monitor"></a><a id="model-routing"></a><a id="terminal-workspace"></a><a id="see-what-your-pc-is-doing"></a><a id="plan-before-you-send"></a><a id="a-real-control-room-for-power-users"></a><a id="see-your-hardware-working-in-real-time"></a>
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

<a id="benchmark-your-own-pc"></a><a id="compare-a-tuning-preset-with-your-baseline"></a><a id="track-performance-across-sessions"></a><a id="make-the-setup-your-own"></a><a id="find-your-pcs-sweet-spot"></a><a id="benchmarks-that-measure-speed-and-completed-work"></a>
## Find faster settings you can verify

See what actually works well on your PC. **Benchmark My PC** measures your starting performance, **Optimize My PC** tries alternative settings, and **Compare profiles** measures how quickly the model answers and how many coding and tool-call checks pass using the same model and context. You can turn your own tasks into repeatable benchmarks, track results over time and restore verified presets.

In the matched 30B coding study, the model passed both tool-call checks, completed a multi-file refactor, and correctly retrieved identifiers from a 12K-token prompt at both GPU budgets. It passed two of three coding tasks per budget. The 8 GiB coding run added 7.15 GiB of GPU memory (8.27 GiB system-wide peak).

[Benchmark and tune your PC](docs/guide/models.md#benchmark-and-tune-your-pc) · [Compare profiles](docs/GUIDE.md#compare-profiles-on-your-machine) · [Benchmark history](docs/guide/models.md#sustained-tests-and-history) · [Coding results and raw reports](docs/benchmarks/8-12-gib.md) · [Reproduce the hardware study](docs/GUIDE.md#matched-hardware-benchmarks)

<a id="safe-updates"></a><a id="update-without-losing-a-working-setup"></a>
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

<a id="coding-tools"></a><a id="claude-code-on-your-own-gpu"></a><a id="claude-code"></a><a id="codex-cli"></a><a id="bring-local-ai-to-your-development-tools"></a>
## Power the development tools you already use

Use your local model in the editor or coding agent you already work with. **Connect to Vulcaris** in Basic or Power mode gives you copyable settings and connection tests for VS Code, Continue, Claude Code, Codex CLI, OpenCode, Open WebUI and compatible clients. Your model is served through OpenAI-compatible **Chat Completions and Responses** or Anthropic-compatible **Messages** APIs.

[Connect a client](docs/GUIDE.md#connect-coding-tools) · [Try OpenCode locally](examples/opencode/README.md) · [CLI and API reference](docs/GUIDE.md)

External clients manage their own permissions and network access. [Privacy controls and storage details](docs/guide/privacy.md).

---

<a id="for-developers"></a>
## Explore Vulcaris

- **Learn** — [User guide](docs/README.md) · [Sample workflows](examples/README.md) · [Model and hardware guide](docs/guide/models.md)
- **Build** — [CLI and API reference](docs/GUIDE.md) · [Build from source](docs/GUIDE.md#quick-start-from-source) · [Projects reference](docs/PROJECTS.md)
- **Investigate** — [Published benchmarks](docs/benchmarks/8-12-gib.md) · [Roadmap and evidence](docs/ROADMAP.md) · [Platform validation](docs/PLATFORM-VALIDATION.md)

*Historical studies and recordings use the product name and interface from the tested version. Some recordings shorten wait times.*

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
