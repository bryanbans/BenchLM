[Vulcaris](../README.md) / [User guide](README.md)

# Behind the Vulcaris demos

The [three recordings](../README.md#put-local-ai-to-work) were made on one Windows PC. The first two use Vulcaris 0.42.1 and the weekly update uses 0.43.0. We shortened waits and held results on screen for readability. The additional tests below include earlier versions and separate runs. Timings vary by machine.

[Memory](#running-a-larger-model) · [Private files](#checking-the-letter) · [AI agent](#checking-the-agent) · [Coding](#checking-the-code) · [Model comparison](#choosing-between-two-models) · [Tuning](#compare-settings-on-your-own-pc) · [Routing](#see-why-studio-picked-a-model) · [Updates](#should-you-keep-the-new-engine)

## Running a larger model

[Watch the setup and memory demo](https://bryanbans.github.io/Vulcaris/gpu.html)

The opening shows the setup wizard suggesting an installed 7B model and an example chat. The larger model and its benchmark come from separate runs on the same machine. The last screen shows where to compare settings. It does not claim a speedup from tuning.

We ran a **17.28 GiB model** with a **16 GiB graphics card**. Vulcaris made room by keeping part of the model in the computer’s main memory. That gives you more models to choose from on the same hardware.

**How fast was it?** In the video, Qwen3 30B-A3B wrote at a median speed of **92 tokens per second** across nine short replies. It passed **one of two** exact-answer checks. Try a question you know the answer to, then [compare it with a smaller model](#choosing-between-two-models).

We used an RTX 5070 Ti and 63 GiB of usable system memory. A token is a small piece of text, often part of a word.

**Working with long documents?** In a separate test, changing how the model used system memory cut the time to read a 12,000-token prompt from **2.8 to 2.3 seconds**. Reply speed barely changed.

### Compare all three memory budgets and check the answers

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/prefill-small.webp">
    <img src="images/prefill.webp" alt="Qwen3 30B-A3B Q4_K_M on a 16 GiB RTX 5070 Ti. For a 12K prompt, input throughput rose from 4,288 to 5,142 tokens per second. Reply speed went from 76.1 to 74.5 tokens per second.">
  </picture>
</p>

Switching from memory-mapped loading to pinned RAM increased input throughput by **20%** on the full card at the same precision and placement. The v0.36.0 study used a Ryzen 7 7800X3D, 63 GiB of usable RAM, a 16K context and FP16 cache. The 8 and 12 GiB budgets were simulated on the same 16 GiB card. The chart includes short-prompt reply speeds. Individual long-prompt runs sometimes slowed down with either loading method.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/readme-performance-mobile.webp">
    <img src="images/readme-performance.webp" alt="Qwen3 30B-A3B 12K prompt processing improved from 2,741 to 3,670 tokens/s at 8 GiB (+34%), from 2,744 to 3,826 at 12 GiB (+39%), and from 4,288 to 5,142 on the full 16 GiB card (+20%). Short-prompt generation after pinned loading was 44.0, 47.1 and 84.6 tokens/s respectively.">
  </picture>
</p>

At the 12 GiB budget, three temperature-zero prompts produced identical 300-token answers with and without pinned loading. That small check covers only those prompts. Vulcaris reserves 0.9 GiB of graphics memory for MoE models to reduce the risk of Windows moving allocations to slower shared memory. Earlier spills slowed prompt processing by up to 20×.

[Exact benchmark values and test conditions](benchmarks/8-12-gib.md#pinned-loading-on-one-16-gib-card) · [Memory headroom and caveats](ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360)

**Try it on your PC.** Run [Benchmark My PC](guide/models.md#benchmark-and-tune-your-pc) before changing settings. Compare time to first word, generation speed and checks passed. Keep the faster setup only if it still handles the task you need.

## Checking the letter

We attached a [fictional insurance letter](../examples/private-documents/README.md) to Qwen 2.5 Coder 7B with Offline Lock on. We asked “Why was my claim denied? When must my appeal arrive? Cite both pages.” The reply linked to both pages. It said to submit by December 18, 2026, without explaining the receipt rule.

We followed up with “Is a postmark enough? Show me the exact words in the letter and cite the page.” The answer correctly said no. Its reference was marked unverified. We opened page 2 from the first answer and checked the receipt language there. The last ten seconds show a separate five-file review.

## Checking five files

[Watch the private files demo](https://bryanbans.github.io/Vulcaris/sop.html) · [Get the files, prompts and both answers](../examples/project-review/README.md)

We attached two PDF plans, a text note and two CSV spreadsheets to a new chat with Offline Lock on. We used the packaged Windows app, Qwen3 30B-A3B, manual selection and an 8,192-token context. This was a separate run from the speed test in the first video.

The [recorded answer](../examples/project-review/answer.txt) found a late test and a possible $250 overrun. We opened citations to all five sources. The answer missed the old publishing task and the March 12 decision deadline. A [more specific prompt](../examples/project-review/guided.txt) produced a [different mistake](../examples/project-review/guided-answer.txt). The model treated a decision about approval as an instruction to approve. Check the original passages before acting.

## Checking the daily checklist

The print shop exercise below is a separate example for business owners.

It’s 8:15 at a print shop. A customer needs a rush job today. Finance says to wait for the deposit. The press instructions say to start anyway. **Can the team start printing?**

With **Offline Lock** on, we gave Vulcaris five fictional files, including the shop’s private ledger. The owner could open both conflicting passages, settle the rule and turn it into a checklist the crew could use without seeing the books.

**One job ready, two on hold.** The owner decided that rush orders still need a full deposit. Qwen3 30B-A3B applied that rule, caught a missing written approval on another order and got **all three decisions right**. The staff checklist shows what to do and when, with no dollar amounts.

**[Try the five files](../examples/daily-sop/README.md)** · [Read the model’s draft](../examples/daily-sop/results/30b-revised.txt) · [Try a single private letter](../examples/private-documents/README.md)

### What did the owner still need to catch?

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/shift-small.webp">
    <img src="images/shift.webp" alt="Print shop sample. Qwen3 30B-A3B produced four timed steps and three correct decisions. Release P-101 for setup. Hold P-102 and P-103.">
  </picture>
</p>

In an [earlier draft](../examples/daily-sop/results/30b-revised.txt), the model left out who to notify when the test sheet fails. The [reviewed reference sheet](../examples/daily-sop/shift-sheet.html) restores that instruction. Three 7B first drafts each released one blocked job. A follow-up corrected the board but still told the press lead to start unpaid rush orders.

In a separate automated Windows run on an RTX 5070 Ti with the 30B model already loaded, attaching the files, opening nine citation links across all five sources and generating both drafts took **34.4 seconds**. Human review time is separate. Check every instruction before handing a procedure to staff.

**Before using personal files**, review [privacy and storage](guide/privacy.md). Private Session keeps new messages out of chat history. Saved databases are unencrypted. [Check citations](guide/files.md) · [Keep folders searchable and draft recurring reports](guide/workflows.md)

## Checking the weekly update

[Watch the Basic demo](https://bryanbans.github.io/Vulcaris/agent.html) · [Try the two notes](../examples/weekly-review/README.md)

We used **Friday executive review** with Offline Lock on and Qwen 2.5 Coder 7B already loaded. We chose **Run now** for the first draft. The video shows the Friday schedule. We did not wait for a scheduled run.

The draft assigned the flyer to Jo by Thursday and the van to Sam by Friday. It mentioned the deposit in the summary but listed no blocker for Sam. The summary also introduced pending work as completed. **Inspect** showed that the rental office was still waiting for a deposit. Review the draft before sharing it.

[Workflows](guide/workflows.md) creates local reports. It cannot send email, edit your source notes or operate other apps.

## Checking the agent

The optional examples below use a separate app for file edits.

[Watch the meeting follow-up demo](https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/03-OpenCode.mp4) · [Inspect the notes, request, drafts and attempts](../examples/meeting-notes/README.md)

Vulcaris ran Qwen 2.5 Coder 7B. OpenCode carried out the file operations. The video combines Studio recordings with formatted views of actual files and tool events. The agent had no email delivery tool. The source write denial came from a separate attempt. The featured run saved two files, including an unwanted internal cost in the task list. The final ten seconds show a separate coding comparison.

## Checking the code

[Watch the coding comparison at the end of the OpenCode demo](https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/03-OpenCode.mp4)

Ask an AI agent to fix a bug across two files while the model runs on your PC. We connected **OpenCode** to **Qwen 2.5 Coder 7B** through Vulcaris and asked it to replace customer email addresses in the app’s logs with internal IDs.

**Two attempts, one passing fix.** The first edit took **3.3 seconds** and broke the way other code calls both functions. The second took **3.5 seconds** and passed both file checks. OpenCode made the edits. The demo’s separate checker caught the difference.

**[Run the OpenCode demo](../examples/local-agent/README.md)** · [Read the prompt](../examples/local-agent/prompt.txt) · [Inspect four additional runs](../examples/local-agent/opencode-results.json)

The local model needs no paid API key. Before trying private code, check your agent’s provider, permissions and network settings. Offline Lock applies to Vulcaris only.

### See the failed edit and verify the local connection

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/opencode-small.webp">
    <img src="images/opencode.webp" alt="OpenCode run 2 of 4. Qwen 2.5 Coder 7B served by Vulcaris. OpenCode wrote export.py and invite.py in 3.8 seconds with the model already loaded. Both file checks passed.">
  </picture>
</p>

```diff
- def export(user, log):
+ def export(log, user):
```

In four separate trials, OpenCode reported two writes each time. **Three of four edits passed.** The fourth reversed both functions’ arguments, as shown above.

We ran OpenCode 1.19.6 against Vulcaris 0.42.1 on a Windows PC with a 16 GiB RTX 5070 Ti. Qwen 2.5 Coder 7B was already loaded. Four fresh projects took **61.1, 3.8, 3.7 and 3.7 seconds**. The first run overlapped other runs. The panel shows the second run. The Python launcher prepares the sample and checks the files. OpenCode makes the requests and writes the edits.

In **Power → Monitor & Logs**, look for the external client, the local model and tool calls on `/v1/chat/completions`. To connect your own editor, open **Connect to Vulcaris**.

[Claude Code, OpenCode and other clients](GUIDE.md#connect-coding-tools) · [Review Git changes](PROJECTS.md) · [API-only comparison](../examples/local-agent/README.md#compare-with-the-api-only-check)

## Choosing between two models

For a separate coding suite, **we’d start with 7B**. Under the same simulated 8 GiB budget, Qwen 2.5 Coder 7B generated code at **148.4 tokens/s** and Qwen3 30B-A3B at **42.4**. Both passed the multi-file refactor and both tool checks. Both missed the edge-case algorithm task.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/choice-small.webp">
    <img src="images/choice.webp" alt="On a 16 GiB RTX 5070 Ti with simulated memory budgets, 7B reached 148.4 tokens/s at 8 GiB. 30B reached 42.4 at 8 GiB and 46.0 at 12 GiB. Each passed 2/3 coding and 2/2 tool checks with Q4_K_M weights and FP16 cache.">
  </picture>
</p>

Giving the 30B model a **12 GiB budget** brought it to **46.0 tokens/s**. It still passed **2 of 3 coding tasks**. If the larger model catches a bug the smaller one misses in your repository, that could change the decision.

### How we tested

Single runs on one Windows PC with an RTX 5070 Ti **16 GiB**, using v0.34.0 and llama.cpp b13171. Both models used Q4_K_M weights, FP16 cache and a 16,384-token context. This compares models and budgets. Isolating the effect of quantization would require testing the same model at another precision.

| Model / simulated budget | Peak VRAM | Coding | Tool checks |
| --- | ---: | ---: | ---: |
| 7B / 8 GiB | 6.47 GiB | 2/3 | 2/2 |
| 30B / 8 GiB | 8.27 GiB | 2/3 | 2/2 |
| 30B / 12 GiB | 9.56 GiB | 2/3 | 2/2 |

The 30B run at the lower target added 7.15 GiB to existing GPU usage, pushing the system above 8 GiB. Both 30B runs retrieved identifiers from 12,221 prompt tokens. The suite’s multi-file task covered venue booking rules. Its tool checks are separate from the OpenCode runs.

[7B report](benchmarks/8-gib-7b-v0.34.0.json) · [30B at 8 GiB](benchmarks/8-gib-30b-v0.34.0.json) · [30B at 12 GiB](benchmarks/12-gib-30b-v0.34.0.json)

**Physical 8 and 12 GiB cards still need testing.** [Inspect the full study](benchmarks/8-12-gib.md) · [Reproduce it](GUIDE.md#matched-hardware-benchmarks) · [Share a hardware result](https://github.com/bryanbans/Vulcaris/issues/new?template=hardware-benchmark.yml)

## Set up your PC

### One workspace, two levels of control

Use **Basic** for guided setup, chat and files. Choose **Power** in the Studio header to see live GPU activity, build custom tests or review a Git diff. Your models and chats stay in place. You can benchmark, tune and connect an editor in either mode.

[Setup guide](guide/start.md) · [Troubleshooting](guide/help.md) · [Linux and macOS engineering previews](PLATFORM-VALIDATION.md)

### Compare settings on your own PC

1. **Benchmark My PC** records a baseline. Keep the model and context fixed.
2. **Optimize My PC** tries other settings. Pick a candidate and choose **Compare with baseline**.
3. **Compare profiles** shows speed alongside coding and tool checks. If a faster profile misses a check, inspect the failure before switching.

[Benchmark and tune your PC](guide/models.md#benchmark-and-tune-your-pc) · [Compare profiles](GUIDE.md#compare-profiles-on-your-machine) · [Benchmark history](guide/models.md#sustained-tests-and-history)

## What can your PC run?

**No dedicated GPU?** Start on CPU. These estimates assume a 4,096-token context window. That’s how much text the model can work with at once.

| Free system RAM | Models to try first |
| --- | --- |
| Around 4 GiB | A small 1.5B model |
| 8 GiB or more | Explore 3B or 7B models |

**Have a GPU?** Studio estimates how much fits in graphics memory and what can stay in system RAM. For supported mixture-of-experts (MoE) models like Qwen3 30B-A3B, Vulcaris can split expert weights across both and keep attention on the GPU.

**Already have a GGUF?** [Open it where it lives](GUIDE.md#open-your-own-gguf). No copying or conversion. You can also [check acceleration](GUIDE.md#acceleration-check) and explore models on Hugging Face.

### GPU support, model formats and download checks

Run on CPU, NVIDIA CUDA or Vulkan on compatible GPUs, including AMD and Intel. Native AMD HIP is experimental. Physical testing on discrete AMD cards is still pending.

Open compatible split GGUF files, vision models and formats such as NVFP4 in place. For catalog downloads, Vulcaris pins the repository revision, displays the recorded license and verifies the file size and SHA-256 checksum.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/readme-models-mobile.webp">
    <img src="images/readme-models.webp" alt="Studio lists model sizes and estimated fit. The GGUF dialog accepts a local file and an optional vision projector.">
  </picture>
</p>

[Choose a model and check your hardware](guide/models.md) · [Open your own GGUF](GUIDE.md#open-your-own-gguf) · [Check acceleration](GUIDE.md#acceleration-check)

## Did a faster setting change the answer?

Start with **Quality (lossless)**. Vulcaris keeps the model’s published weights and uses every layer and expert. If you choose a smaller cache or limit reasoning, Studio labels the trade-off so you can retest the answers you care about.

### See which settings can change an answer

**Quality (lossless)** keeps the published weights, every layer and expert, and an FP16 working cache. Reasoning stays within the limits of your request. Vulcaris respects the sampling settings your app sends and rejects prompts that exceed the context window.

**Balanced** uses a Q8_0 cache and **Max Speed** uses Q4_0. Both reduce cache precision. You can also cap reasoning separately. Inspect **Model settings** or run `vulcaris-cli status` for the effective settings and runtime command.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/readme-quality-mobile.webp">
    <img src="images/readme-quality.webp" alt="Four actual quality labels. Full quality: placement, flash attention and context size. Wording may vary: parallel requests and prompt-cache reuse. Reduced precision: Q8_0 or Q4_0 KV cache. Can change answers: reasoning turned off or capped.">
  </picture>
</p>

[Quality guarantees and evidence](ROADMAP-EVIDENCE.md#settings-in-effect-in-v0340) · [Performance profiles](GUIDE.md#performance-profiles) · [Every effective setting](GUIDE.md#see-every-setting-in-effect) · [Compare profiles on your PC](GUIDE.md#compare-profiles-on-your-machine)

### See why Studio picked a model

With multiple models installed, select **Automatic**. Ask about the shop’s rush policy, then start a fresh chat and request a Python function that removes email addresses from logs. Expand the [model explanation](guide/models.md#watch-a-routing-decision) above the message box to see how the task, available memory and context influenced the choice. Studio can switch models for code or keep the same one if it still fits best.

### Find out why a reply slowed down

Open **Power → Power tools → Monitor & Logs**. If the first word takes a while, check how quickly the model reads the prompt. If the reply slows midstream, check generation speed, temperature and GPU memory. Studio distinguishes planned use of pinned RAM from a spill into slower shared memory.

### Run multiple chats or coding tools at once

When the model and caches fit on the GPU, parallel requests can each keep their full context. Preview how much room a message and its images need before sending. Cancel an individual request or clear idle caches to free up resources.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/readme-controls-mobile.webp">
    <img src="images/readme-controls.webp" alt="Live resource charts and a recorded Codex CLI API request. Two concurrent 400-token replies with a 7B model took 2.78 seconds versus 2.67–2.69 seconds for one on an RTX 5070 Ti, with separate 8K contexts.">
  </picture>
</p>

[Live monitoring](GUIDE.md#live-resource-monitor) · [Memory warning evidence](ROADMAP-EVIDENCE.md#spill-warnings-in-v0361) · [Parallel requests](GUIDE.md#parallel-requests) · [Context planner](GUIDE.md#plan-for-a-specific-request) · [Measured concurrency results](ROADMAP-EVIDENCE.md#parallel-requests-in-v0310)

### Should you keep the new engine?

In a recorded engine test, a new llama.cpp build took **26.26 seconds** to load a model that normally took about **2.3 seconds**. Would you roll it back? Vulcaris ran both builds again. On the second try the new one loaded in **2.28 seconds**, and both builds passed the same **1 of 2** chat checks. Vulcaris kept the update. [See all four runs](ROADMAP-EVIDENCE.md#engine-updates-with-a-speed-check-in-v0400).

In **Privacy & network**, choose **Check for a new build**, then select the update with a speed check. Vulcaris tests both engines with the same installed catalog chat model and settings before switching. If the candidate looks slower, it repeats the comparison and uses each build’s best result. **Roll back** restores the previous engine.

### What counts as slower? How do I go back?

The speed check rejects a generation slowdown of at least 10%, clearly longer loading or first-token time, or fewer passed checks. Small regressions can slip through. The CLI’s unchecked option skips this test. Engine downloads require network access and the test interrupts the running model. The recorded update took 1 minute 59 seconds including downloads.

**Update recommended.** [Version 0.42.1](../CHANGELOG.md) strengthens access checks for local Studio data. [All Windows releases](https://github.com/bryanbans/Vulcaris/releases/latest)

The optional Windows updater verifies a signed checksum and checks that the new desktop starts before switching. After an app or engine update, rerun your last benchmark in Studio or use `vulcaris-cli update-check`. Compare time to first word, generation speed and checks passed.

- **Restore the app** from **Start → Vulcaris (previous version)** with your existing data.
- **Restore the engine** separately with **Privacy & network → Roll back**.

[Verified updates and recovery](guide/start.md#upgrade-or-uninstall) · [Update benchmark evidence](ROADMAP-EVIDENCE.md#benchmark-check-after-updates) · [Roadmap](ROADMAP.md)
