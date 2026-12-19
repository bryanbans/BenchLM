<h1 align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/horizon-mobile.webp">
    <img src="docs/images/horizon.webp" alt="Vulcaris — Local AI, from first chat to full control.">
  </picture>
</h1>

<p align="center">
  <strong>Find a local AI model that fits your PC. Test it on work you actually do.</strong><br>
  Vulcaris checks your hardware and runs AI privately on Windows. Turn a document question or a Python bug into a repeatable test, then compare two models on accuracy, speed and GPU memory.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/Vulcaris-0.42.1-windows-x64-setup.exe"><img src="docs/images/get-windows.png" width="256" height="48" alt="Download Vulcaris 0.42.1 for Windows x64"></a><br>
  <strong>v0.42.1</strong> ·
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/Vulcaris-0.42.1-windows-x64.zip">Portable ZIP</a> ·
  <a href="#put-local-ai-to-work">See the demos</a><br>
  Free and open source · Windows x64 · No account or terminal required
</p>

> **Before installing**, [verify your download](docs/guide/start.md#verify-the-windows-download). The Windows installer and executables are unsigned, so Windows may show an unknown-publisher warning.

<p align="center">
  <a href="#quick-start">First chat</a> · <a href="#hardware">Will it run?</a> · <a href="#benchmarks">Benchmark results</a> · <a href="#coding-tools">Connect an editor</a> · <a href="docs/README.md">User guide</a>
</p>

<a id="why-benchlm"></a><a id="what-benchlm-does"></a><a id="what-you-can-do"></a><a id="who-is-benchlm-for"></a><a id="quick-start"></a><a id="guided-workflows"></a><a id="up-and-running-in-3-steps"></a><a id="see-it-in-action"></a><a id="get-started-on-windows"></a><a id="start-your-first-local-session"></a>
## Get your first answer offline

1. **Tell Vulcaris what you want to do.** Choose chat, coding or images in the [setup wizard](docs/guide/start.md#setup-wizard). Studio checks free graphics memory, RAM and storage before recommending a model.
2. **Review the download.** Check the engine and model sizes, or open a compatible GGUF model you already have. Once both are installed, turn on **Offline Lock** to block remote connections from Vulcaris.
3. **Start the model and paste this into Chat.** Check whether both people get the right task and deadline.

> Turn these notes into a two-row table with owner, action and deadline. Maya books the telescope by Tuesday. Leo checks the weather on Friday.

<img src="docs/images/studio-first-answer.png" alt="Vulcaris in Basic mode with Offline Lock enabled. The local model assigns Maya the telescope booking by Tuesday and Leo the weather check on Friday.">

*Studio 0.42.1 with Qwen 2.5 Coder 1.5B and Offline Lock enabled. Answers vary by model.*

<a id="basic-or-power"></a>
### One workspace, two levels of control

Use **Basic** for guided setup, chat and files. Choose **Power** in the Studio header to see live GPU activity, build custom tests or review a Git diff. Your models and chats stay in place. You can benchmark, tune and connect an editor in either mode.

[Setup guide](docs/guide/start.md) · [Troubleshooting](docs/guide/help.md) · [Linux and macOS engineering previews](docs/PLATFORM-VALIDATION.md)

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

<a id="benchmarks"></a><a id="what-can-my-pc-run"></a><a id="coding-results"></a><a id="a-30b-model-an-8-gib-gpu-memory-budget"></a><a id="run-bigger-models-within-your-memory-budget"></a><a id="run-a-30b-model-at-816-gib-vram-targets"></a>
## How much did the model get right at 46 tokens per second?

In a Windows coding benchmark, **Qwen3 30B-A3B** refactored multiple files, found identifiers in a long prompt and passed both tool checks. It also **failed an algorithm task involving edge cases**. A speed score alone would have hidden that miss.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/coding-run-mobile.webp">
    <img src="docs/images/coding-run.webp" alt="Single Windows 11 run of Qwen3 30B-A3B on llama.cpp b13171 with a simulated 12 GiB budget on a 16 GiB RTX 5070 Ti. Code generation reached 46.0 tokens/s. The model retrieved identifiers from 12,221 prompt tokens and passed two of three coding tasks and both tool checks.">
  </picture>
</p>

**One physical RTX 5070 Ti with 16 GiB of VRAM.** We simulated two memory budgets on that card. At 8 GiB the model generated 42.4 tokens/s. At 12 GiB it reached 46.0. Both runs passed the same two of three coding tasks. At the lower target, usage rose by 7.15 GiB to a system-wide peak of **8.27 GiB**. Physical 8 and 12 GiB cards still need testing.

[Inspect the runs and raw data](docs/benchmarks/8-12-gib.md) · [Reproduce the study](docs/GUIDE.md#matched-hardware-benchmarks)

<a id="benchmark-your-own-pc"></a><a id="compare-a-tuning-preset-with-your-baseline"></a><a id="track-performance-across-sessions"></a><a id="make-the-setup-your-own"></a><a id="find-your-pcs-sweet-spot"></a><a id="benchmarks-that-measure-speed-and-completed-work"></a>
### Turn a wrong answer into your own benchmark

Did your model miss the $42,060 overrun? In the Ridgeway chat, ask one follow-up question.

> How many dollars over budget were Q3 standby labor and rush fees combined? Return the total as a whole number named overrun, without commas or currency symbols.

Switch to **Power** and choose **Make a benchmark** in Chat. Check that the workbook is listed, enter `overrun = 42060` as the check and save. Vulcaris keeps the answer key out of the prompt. Compare two installed models on the same question, then check elapsed time and peak GPU memory for the ones that got it right.

Prefer code? [Test a fix for Nightshift](examples/nightshift/README.md#benchmark-a-fix) in the isolated Python sandbox. A 58-second exposure fits in one minute with readout. A 60-second exposure doesn’t. Can your model handle both?

### Tune the model that passed

1. **Benchmark My PC** records a baseline. Keep the model and context fixed.
2. **Optimize My PC** tries other settings. Pick a candidate and choose **Compare with baseline**.
3. **Compare profiles** shows speed alongside coding and tool checks. If a faster profile misses a check, inspect the failure before switching.

[Benchmark and tune your PC](docs/guide/models.md#benchmark-and-tune-your-pc) · [Compare profiles](docs/GUIDE.md#compare-profiles-on-your-machine) · [Benchmark history](docs/guide/models.md#sustained-tests-and-history)

<a id="hardware"></a><a id="models"></a><a id="will-it-run-on-my-pc"></a><a id="a-model-that-fits-your-pc"></a><a id="model-fit"></a><a id="bring-your-hardware-and-your-models"></a>
## What can your PC run?

**No dedicated GPU?** Start on CPU. These estimates assume a 4,096-token context window. That’s how much text the model can work with at once.

| Free system RAM | Models to try first |
| --- | --- |
| Around 4 GiB | A small 1.5B model |
| 8 GiB or more | Explore 3B or 7B models |

**Have a GPU?** Studio estimates how much fits in graphics memory and what can stay in system RAM. For supported mixture-of-experts (MoE) models like Qwen3 30B-A3B, Vulcaris can split expert weights across both and keep attention on the GPU.

<a id="your-own-models"></a><a id="use-the-gguf-files-you-already-own"></a>
**Already have a GGUF?** [Open it where it lives](docs/GUIDE.md#open-your-own-gguf). No copying or conversion. You can also [check acceleration](docs/GUIDE.md#acceleration-check) and explore models on Hugging Face.

<details>
<summary><strong>GPU support, model formats and download checks</strong></summary>

Run on CPU, NVIDIA CUDA or Vulkan on compatible GPUs, including AMD and Intel. Native AMD HIP is experimental. Physical testing on discrete AMD cards is still pending.

Open compatible split GGUF files, vision models and formats such as NVFP4 in place. For catalog downloads, Vulcaris pins the repository revision, displays the recorded license and verifies the file size and SHA-256 checksum.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-models-mobile.webp">
    <img src="docs/images/readme-models.webp" alt="Studio lists model sizes and estimated fit. The GGUF dialog accepts a local file and an optional vision projector.">
  </picture>
</p>

[Choose a model and check your hardware](docs/guide/models.md) · [Open your own GGUF](docs/GUIDE.md#open-your-own-gguf) · [Check acceleration](docs/GUIDE.md#acceleration-check)

</details>

<details>
<summary><strong>How pinned RAM changed the time to read a long prompt</strong></summary>

On CUDA with enough free RAM, Vulcaris can keep expert weights in pinned memory that the GPU can access efficiently. In a separate test on the same card, this increased **12,000-token input throughput** by up to **39%**. The chart separates reading the prompt from generating the reply.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-performance-mobile.webp">
    <img src="docs/images/readme-performance.webp" alt="Qwen3 30B-A3B 12K prompt processing improved from 2,741 to 3,670 tokens/s at 8 GiB (+34%), from 2,744 to 3,826 at 12 GiB (+39%), and from 4,288 to 5,142 on the full 16 GiB card (+20%). Short-prompt generation after pinned loading was 44.0, 47.1 and 84.6 tokens/s respectively.">
  </picture>
</p>

At the 12 GiB budget, three temperature-zero prompts produced identical 300-token answers with and without pinned loading. That small check covers only those prompts. Vulcaris reserves 0.9 GiB of graphics memory for MoE models to reduce the risk of Windows moving allocations to slower shared memory. Earlier spills slowed prompt processing by up to 20×.

[Exact benchmark values and test conditions](docs/benchmarks/8-12-gib.md#pinned-loading-on-one-16-gib-card) · [Memory headroom and caveats](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360)

</details>

<a id="full-quality"></a><a id="full-quality-with-every-setting-shown"></a><a id="your-model-your-quality-settings"></a><a id="full-model-quality-comes-first"></a><a id="full-quality-by-default-every-setting-explained"></a>
## Did a faster setting change the answer?

Start with **Quality (lossless)**. Vulcaris keeps the model’s published weights and uses every layer and expert. If you choose a smaller cache or limit reasoning, Studio labels the trade-off so you can retest the answers you care about.

<details>
<summary><strong>See which settings can change an answer</strong></summary>

**Quality (lossless)** keeps the published weights, every layer and expert, and an FP16 working cache. Reasoning stays within the limits of your request. Vulcaris respects the sampling settings your app sends and rejects prompts that exceed the context window.

**Balanced** uses a Q8_0 cache and **Max Speed** uses Q4_0. Both reduce cache precision. You can also cap reasoning separately. Inspect **Model settings** or run `vulcaris-cli status` for the effective settings and runtime command.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-quality-mobile.webp">
    <img src="docs/images/readme-quality.webp" alt="Four actual quality labels. Full quality: placement, flash attention and context size. Wording may vary: parallel requests and prompt-cache reuse. Reduced precision: Q8_0 or Q4_0 KV cache. Can change answers: reasoning turned off or capped.">
  </picture>
</p>

[Quality guarantees and evidence](docs/ROADMAP-EVIDENCE.md#settings-in-effect-in-v0340) · [Performance profiles](docs/GUIDE.md#performance-profiles) · [Every effective setting](docs/GUIDE.md#see-every-setting-in-effect) · [Compare profiles on your PC](docs/GUIDE.md#compare-profiles-on-your-machine)

</details>

<a id="monitor"></a><a id="live-monitor"></a><a id="model-routing"></a><a id="terminal-workspace"></a><a id="see-what-your-pc-is-doing"></a><a id="plan-before-you-send"></a><a id="a-real-control-room-for-power-users"></a><a id="see-your-hardware-working-in-real-time"></a>
### See why Studio picked a model

With multiple models installed, select **Automatic**. Ask about the weather notes, then ask for a Python function to count exposures. Expand the [model explanation](docs/guide/models.md#watch-a-routing-decision) above the message box to see how the task, available memory and context influenced the choice. Studio can switch models for code or keep the same one if it still fits best.

### Find out why a reply slowed down

Open **Power → Power tools → Monitor & Logs**. If the first word takes a while, check how quickly the model reads the prompt. If the reply slows midstream, check generation speed, temperature and GPU memory. Studio distinguishes planned use of pinned RAM from a spill into slower shared memory.

<details>
<summary><strong>Run multiple chats or coding tools at once</strong></summary>

When the model and caches fit on the GPU, parallel requests can each keep their full context. Preview how much room a message and its images need before sending. Cancel an individual request or clear idle caches to free up resources.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/readme-controls-mobile.webp">
    <img src="docs/images/readme-controls.webp" alt="Live resource charts and a recorded Codex CLI API request. Two concurrent 400-token replies with a 7B model took 2.78 seconds versus 2.67–2.69 seconds for one on an RTX 5070 Ti, with separate 8K contexts.">
  </picture>
</p>

[Live monitoring](docs/GUIDE.md#live-resource-monitor) · [Memory warning evidence](docs/ROADMAP-EVIDENCE.md#spill-warnings-in-v0361) · [Parallel requests](docs/GUIDE.md#parallel-requests) · [Context planner](docs/GUIDE.md#plan-for-a-specific-request) · [Measured concurrency results](docs/ROADMAP-EVIDENCE.md#parallel-requests-in-v0310)

</details>

<a id="coding-tools"></a><a id="claude-code-on-your-own-gpu"></a><a id="claude-code"></a><a id="codex-cli"></a><a id="bring-local-ai-to-your-development-tools"></a>
## Bring your local model into your editor

Open **Connect to Vulcaris**, choose your client, copy the settings and run the connection test. Keep Studio open to watch requests as you work.

- **Editors and agents** — VS Code, Continue, Claude Code, Codex CLI and [OpenCode](examples/opencode/README.md).
- **Chat and custom apps** — Open WebUI, OpenAI-compatible Chat Completions and Responses, or Anthropic-compatible Messages.

External clients control their own network access and permissions. [Connect a client](docs/GUIDE.md#connect-coding-tools) · [CLI and API reference](docs/GUIDE.md) · [Privacy controls](docs/guide/privacy.md)

<a id="safe-updates"></a><a id="update-without-losing-a-working-setup"></a>
## Keep a setup you can return to

**Update recommended.** [Version 0.42.1](CHANGELOG.md) strengthens access checks for local Studio data. [All Windows releases](https://github.com/bryanbans/Vulcaris/releases/latest)

The optional Windows updater verifies a signed checksum and checks that the new desktop starts before switching. After an app or engine update, rerun your last benchmark in Studio or use `vulcaris-cli update-check`. Compare time to first word, generation speed and checks passed.

- **Restore the app** from **Start → Vulcaris (previous version)** with your existing data.
- **Restore the engine** separately with **Privacy & network → Roll back**.

[Verified updates and recovery](docs/guide/start.md#upgrade-or-uninstall) · [Update benchmark evidence](docs/ROADMAP-EVIDENCE.md#benchmark-check-after-updates) · [Roadmap](docs/ROADMAP.md)

---

## How does Vulcaris run on your machine?

The published GPU results come from one PC. If you have a laptop, integrated graphics or a physical 8 or 12 GiB card, your experience can help the next person decide what to try.

**New to local AI?** [Report your first run](https://github.com/bryanbans/Vulcaris/issues/new?template=first-run.yml). Tell us where you got stuck, even if you never reached Chat.

**Already running a model?** Choose **Benchmark My PC** and run a standalone **Quick** baseline with an installed catalog text model. [Share a hardware benchmark](https://github.com/bryanbans/Vulcaris/issues/new?template=hardware-benchmark.yml).

GitHub reports are public. Review exports and anything copied from **Send feedback** for personal details before posting. Windows x64 is the active release. [Linux and macOS](docs/PLATFORM-VALIDATION.md) remain engineering previews with development paused.

<a id="for-developers"></a>
### Explore Vulcaris

- **Learn** — [User guide](docs/README.md) · [Sample workflows](examples/README.md) · [Model and hardware guide](docs/guide/models.md)
- **Build** — [CLI and API reference](docs/GUIDE.md) · [Build from source](docs/GUIDE.md#quick-start-from-source) · [Projects reference](docs/PROJECTS.md)
- **Investigate** — [Published benchmarks](docs/benchmarks/8-12-gib.md) · [Roadmap and evidence](docs/ROADMAP.md) · [Platform validation](docs/PLATFORM-VALIDATION.md)

*Historical studies and recordings use the product name and interface from the tested version. Some recordings shorten wait times.*

### Support Vulcaris

Vulcaris is independently built and free under the [MIT license](LICENSE). Star the repository to bookmark it or [buy Bryan a coffee](https://buymeacoffee.com/bryanbans) to help test more laptops and affordable GPUs.

[Report an issue](https://github.com/bryanbans/Vulcaris/issues/new) · [Bryan on GitHub](https://github.com/bryanbans) · [Hardware partnerships and collaborations on LinkedIn](https://www.linkedin.com/in/bryanbans/)
