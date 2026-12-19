<h1 align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/horizon-mobile.webp">
    <img src="docs/images/horizon.webp" alt="Vulcaris — Local AI, from first chat to full control.">
  </picture>
</h1>

<p align="center">
  <strong>Work with private code and documents on your own PC.</strong><br>
  Vulcaris finds a model that fits your hardware. Connect your coding agent, check a PDF answer against the original page, or compare two models on a task you need done.
</p>

<p align="center">
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/Vulcaris-0.42.1-windows-x64-setup.exe"><img src="docs/images/get-windows.png" width="256" height="48" alt="Download Vulcaris 0.42.1 for Windows x64"></a><br>
  <strong>v0.42.1</strong> ·
  <a href="https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/Vulcaris-0.42.1-windows-x64.zip">Portable ZIP</a> ·
  <a href="#put-local-ai-to-work">See it in action</a><br>
  Free and open source · Windows x64 · No account or terminal required
</p>

> **Before installing**, [verify your download](docs/guide/start.md#verify-the-windows-download). The Windows installer and executables are unsigned, so Windows may show an unknown-publisher warning.

<p align="center">
  <a href="#quick-start">Setup</a> · <a href="#hardware">Will it run?</a> · <a href="#benchmarks">Benchmark results</a> · <a href="#coding-tools">Coding agents</a> · <a href="docs/README.md">User guide</a>
</p>

<a id="smart-secure-safe"></a><a id="choose-what-stays-private"></a><a id="keep-control-of-your-data-and-your-setup"></a><a id="document-analysis"></a><a id="chat-with-your-documents-completely-offline"></a><a id="evidence-based-answers"></a><a id="living-knowledge-base"></a><a id="private-memory"></a><a id="automated-ai-workflows"></a><a id="follow-an-answer-back-to-the-source"></a><a id="put-local-ai-to-work"></a><a id="put-private-local-ai-to-work"></a>
<a id="build-and-test"></a><a id="projects"></a><a id="take-an-idea-from-conversation-to-working-code"></a>
<a id="coding-tools"></a><a id="claude-code-on-your-own-gpu"></a><a id="claude-code"></a><a id="codex-cli"></a><a id="bring-local-ai-to-your-development-tools"></a>
## Your coding agent, without the token bill

A customer’s email address keeps turning up in production logs. Two files log it, and the code has to stay on your machine. Can a local model change both callers without breaking either one?

Start a model, then open **Connect to Vulcaris** for [Claude Code or OpenCode](docs/GUIDE.md#connect-coding-tools). Local inference has **no per-token API fee**. Your hardware and electricity still cost money. Check the client’s provider, permissions and network settings before opening a private repo. Offline Lock only controls Vulcaris.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/audit-small.webp">
    <img src="docs/images/audit.webp" alt="Qwen3 30B-A3B proposed replacing direct email logging with audit(log, &quot;export&quot;, user). Both files passed in 17.1 seconds. Two local tool calls. No changes written.">
  </picture>
</p>

**[Run the two-file check](examples/local-agent/README.md)** with the model already loaded. A small Python client asks for a patch, then checks both proposed files without running the generated code. On one 16 GiB RTX 5070 Ti, Qwen3 30B-A3B routed both log statements through an existing helper that records an internal ID. The check took **17.1 seconds** in Vulcaris 0.42.1. Timings exclude model loading and vary by PC.

<details>
<summary><strong>Try the same job in your own editor</strong></summary>

Copy the [three starter snippets](examples/local-agent/README.md#try-an-editor) into a scratch project. In **Connect to Vulcaris**, copy the settings, test the connection and confirm the local model in **Power → Monitor & Logs**. Ask your agent to propose the change and review the diff before applying it.

> In export.py and invite.py, replace email logging with the audit helper from events.py. Preserve both function signatures and return values. Show me the diff.

The timed run used the [Python API client](examples/local-agent/audit.py). External agents can add their own prompts, tools and network requests. The [OpenCode walkthrough](examples/opencode/README.md) checks connectivity. For a separate test of coding ability, see the [published results](#benchmarks).

[VS Code, Continue, Codex CLI and other clients](docs/GUIDE.md#connect-coding-tools) · [Review Git changes in Projects](docs/PROJECTS.md) · [API reference](docs/GUIDE.md)

</details>

<a id="turn-your-files-into-a-private-knowledge-base"></a>
## The letter you won’t upload

A claim was denied. You need the reason and the last day to appeal. The letter contains a member number and details of care. Once the engine and model are installed, you can disconnect from the internet and check it locally.

**[Download the fictional two-page letter](https://raw.githubusercontent.com/bryanbans/Vulcaris/main/examples/private-documents/claim-decision.pdf)** · [View on GitHub](examples/private-documents/claim-decision.pdf)

Turn on **Offline Lock**, drop the PDF into **Chat** and ask this question.

> Why was this claim denied and when must the appeal arrive? Quote the exact sentence for each with its page number.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/notice-small.webp">
    <img src="docs/images/notice.webp" alt="Vulcaris Studio with Offline Lock on. Qwen 2.5 Coder 7B cites the missing referring provider’s order on page 1 and the December 18, 2026 receipt deadline on page 2.">
  </picture>
</p>

**Check the two links.** Select each citation, then **View original PDF page**. The model paraphrased the letter even though we asked for exact quotes. In one automated Studio run with Qwen 2.5 Coder 7B already loaded, attaching the PDF, getting the answer and opening both original pages took **9.3 seconds** on an RTX 5070 Ti.

<details>
<summary><strong>Reveal the two passages and compare models</strong></summary>

- **Page 1** — “The submitted claim was missing the referring provider’s order.”
- **Page 2** — “We must receive your appeal by December 18, 2026.”

The sample distinguishes receipt from postmark. In one Qwen 2.5 Coder 1.5B run, the answer included the date but no clickable citations and confused the service date with the submission date. For this job we’d choose the 7B run and verify both pages.

To test your models, ask for just the receipt deadline. In **Power → Chat → Make a benchmark**, confirm the PDF is attached and enter `deadline = December 18, 2026` as the check. Compare the same question on two installed models. The field check scores the date. Open the citations separately to check the evidence.

</details>

**Before using personal files**, review [privacy and storage](docs/guide/privacy.md). Private Session keeps new messages out of chat history. Saved databases are unencrypted. [Check citations](docs/guide/files.md) · [Keep folders searchable and draft recurring reports](docs/guide/workflows.md)

<a id="benchmarks"></a><a id="what-can-my-pc-run"></a><a id="coding-results"></a><a id="a-30b-model-an-8-gib-gpu-memory-budget"></a><a id="run-bigger-models-within-your-memory-budget"></a><a id="run-a-30b-model-at-816-gib-vram-targets"></a>
## Would you spend more GPU memory on a 30B model?

For this coding workload, **start with 7B**. Under the same simulated 8 GiB budget, Qwen 2.5 Coder 7B generated code at **148.4 tokens/s** and Qwen3 30B-A3B at **42.4**. Both passed the multi-file refactor and both tool checks. Both missed the edge-case algorithm task.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/choice-small.webp">
    <img src="docs/images/choice.webp" alt="On a 16 GiB RTX 5070 Ti with simulated memory budgets, 7B reached 148.4 tokens/s at 8 GiB. 30B reached 42.4 at 8 GiB and 46.0 at 12 GiB. Each passed 2/3 coding and 2/2 tool checks with Q4_K_M weights and FP16 cache.">
  </picture>
</p>

Giving the 30B model a **12 GiB budget** brought it to **46.0 tokens/s**. It still passed **2 of 3 coding tasks**. If the larger model catches a bug the smaller one misses in your repository, that could change the decision.

<details>
<summary><strong>Inspect memory use, quality settings and the failed test</strong></summary>

Single runs on one Windows PC with an RTX 5070 Ti **16 GiB**, using v0.34.0 and llama.cpp b13171. Both models used Q4_K_M weights, FP16 cache and a 16,384-token context. This compares models and budgets. Isolating the effect of quantization would require testing the same model at another precision.

| Model / simulated budget | Peak VRAM | Coding | Tool checks |
| --- | ---: | ---: | ---: |
| 7B / 8 GiB | 6.47 GiB | 2/3 | 2/2 |
| 30B / 8 GiB | 8.27 GiB | 2/3 | 2/2 |
| 30B / 12 GiB | 9.56 GiB | 2/3 | 2/2 |

The 30B run at the lower target added 7.15 GiB to existing GPU usage, pushing the system above 8 GiB. Both 30B runs retrieved identifiers from 12,221 prompt tokens. The suite’s multi-file task covered venue booking rules. Its tool checks are separate from the email logging example above.

[7B report](docs/benchmarks/8-gib-7b-v0.34.0.json) · [30B at 8 GiB](docs/benchmarks/8-gib-30b-v0.34.0.json) · [30B at 12 GiB](docs/benchmarks/12-gib-30b-v0.34.0.json)

</details>

**Physical 8 and 12 GiB cards still need testing.** [Inspect the full study](docs/benchmarks/8-12-gib.md) · [Reproduce it](docs/GUIDE.md#matched-hardware-benchmarks) · [Share a hardware result](https://github.com/bryanbans/Vulcaris/issues/new?template=hardware-benchmark.yml)

<a id="safe-updates"></a><a id="update-without-losing-a-working-setup"></a>
## Should you keep the new engine?

In a recorded engine test, a new llama.cpp build took **26.26 seconds** to load a model that normally took about **2.3 seconds**. Would you roll it back? Vulcaris ran both builds again. On the second try the new one loaded in **2.28 seconds**, and both builds passed the same **1 of 2** chat checks. Vulcaris kept the update. [See all four runs](docs/ROADMAP-EVIDENCE.md#engine-updates-with-a-speed-check-in-v0400).

In **Privacy & network**, choose **Check for a new build**, then select the update with a speed check. Vulcaris tests both engines with the same installed catalog chat model and settings before switching. If the candidate looks slower, it repeats the comparison and uses each build’s best result. **Roll back** restores the previous engine.

<details>
<summary><strong>What counts as slower? How do I go back?</strong></summary>

The speed check rejects a generation slowdown of at least 10%, clearly longer loading or first-token time, or fewer passed checks. Small regressions can slip through. The CLI’s unchecked option skips this test. Engine downloads require network access and the test interrupts the running model. The recorded update took 1 minute 59 seconds including downloads.

**Update recommended.** [Version 0.42.1](CHANGELOG.md) strengthens access checks for local Studio data. [All Windows releases](https://github.com/bryanbans/Vulcaris/releases/latest)

The optional Windows updater verifies a signed checksum and checks that the new desktop starts before switching. After an app or engine update, rerun your last benchmark in Studio or use `vulcaris-cli update-check`. Compare time to first word, generation speed and checks passed.

- **Restore the app** from **Start → Vulcaris (previous version)** with your existing data.
- **Restore the engine** separately with **Privacy & network → Roll back**.

[Verified updates and recovery](docs/guide/start.md#upgrade-or-uninstall) · [Update benchmark evidence](docs/ROADMAP-EVIDENCE.md#benchmark-check-after-updates) · [Roadmap](docs/ROADMAP.md)

</details>

<a id="why-benchlm"></a><a id="what-benchlm-does"></a><a id="what-you-can-do"></a><a id="who-is-benchlm-for"></a><a id="quick-start"></a><a id="guided-workflows"></a><a id="up-and-running-in-3-steps"></a><a id="see-it-in-action"></a><a id="get-started-on-windows"></a><a id="start-your-first-local-session"></a>
## Start on Windows

1. **[Download Vulcaris](https://github.com/bryanbans/Vulcaris/releases/latest)** and [verify the download](docs/guide/start.md#verify-the-windows-download). Run the installer or extract the portable ZIP.
2. **Open the [setup wizard](docs/guide/start.md#setup-wizard).** Pick a task. Studio checks graphics memory, system RAM and storage, then shows the model and engine download sizes. You can also open an existing GGUF.
3. **Start the model.** Try the [private letter](#turn-your-files-into-a-private-knowledge-base) or [connect a coding agent](#coding-tools). Once you have your model and files, turn on **Offline Lock** to work locally.

<a id="basic-or-power"></a>
### One workspace, two levels of control

Use **Basic** for guided setup, chat and files. Choose **Power** in the Studio header to see live GPU activity, build custom tests or review a Git diff. Your models and chats stay in place. You can benchmark, tune and connect an editor in either mode.

[Setup guide](docs/guide/start.md) · [Troubleshooting](docs/guide/help.md) · [Linux and macOS engineering previews](docs/PLATFORM-VALIDATION.md)

<a id="benchmark-your-own-pc"></a><a id="compare-a-tuning-preset-with-your-baseline"></a><a id="track-performance-across-sessions"></a><a id="make-the-setup-your-own"></a><a id="find-your-pcs-sweet-spot"></a><a id="benchmarks-that-measure-speed-and-completed-work"></a>
### Compare settings on your own PC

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

With multiple models installed, select **Automatic**. Ask about the claim letter, then start a fresh chat and request a Python function that removes email addresses from logs. Expand the [model explanation](docs/guide/models.md#watch-a-routing-decision) above the message box to see how the task, available memory and context influenced the choice. Studio can switch models for code or keep the same one if it still fits best.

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
