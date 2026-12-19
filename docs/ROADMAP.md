# BenchLM roadmap

**Help people choose an AI their computer can run, prove it works for their tasks, and turn it into a private assistant they can use every day.**

[Next Windows iteration](#next-windows-iteration) · [Delivery order](#delivery-order) · [Windows release criteria](#windows-release-criteria) · [Long-term expansion](#long-term-expansion) · [Validation procedures](ROADMAP-VALIDATION.md)

This is the authoritative product plan. The [Windows release](https://github.com/bryanbans/BenchLM/releases/tag/v0.41.0) is **v0.41.0**. The [Windows context study](GUIDE.md#long-context-accuracy-and-capacity) shipped in v0.18.0. Milestones describe outcomes and dependencies. They do not promise release dates.

## Product commitments

- **Local use stays free and complete.** After installing the engine and models, users can chat, work with documents, run local assistants and serve a local API without an account, subscription or internet connection. Optional services must never become prerequisites.
- **People control where data goes.** Start local. Never silently send a request, document, memory, tool result or fallback to another machine. Offline Lock takes precedence over every provider, assistant and workflow setting.
- **Explain the choice.** Basic mode gives one practical recommendation, its main trade-off and a way back. Power mode exposes the model, settings, permissions, evidence and alternatives. Both modes share the same underlying behavior.
- **Full quality by default, every setting shown.** The default profile runs the model file at full precision with every expert and layer. Never skip work, edit requests or reasoning, or lower precision to look faster. Show each setting in effect and label whether it can change answers. Speed claims come with task and tool-call pass rates.
- **Correctness comes first.** Preserve instructions, explicit settings and user data. A faster failure cannot win. Label estimates, measurements on similar hardware, measurements on this PC and independently validated results separately.
- **Keep the project open.** Maintain the [MIT license](../LICENSE), public source, reproducible builds and documented contribution paths. Keep the default local endpoint at `127.0.0.1:4141`. Offer configurable ports with conflict detection and client examples, including 1337. Neither relicensing nor a breaking port change is scheduled.

## Current platform priority

**Windows x64 is the only active development, packaging and automatic CI target.** Windows 11 with an RTX 5070 Ti is the primary physical test system. Windows 10 x64 remains a compatibility target requiring its own installation and recovery checks. A simulated VRAM budget on a 16 GiB card never qualifies a physical smaller GPU.

macOS and Linux remain paused. Preserve their code, validation history and [resumption instructions](PLATFORM-VALIDATION.md). Resume only on explicit direction. No Windows milestone depends on restarting either preview.

## Where BenchLM stands

| Area | Available foundation | What remains open |
| --- | --- | --- |
| Local models | Verified catalog downloads across Qwen, Llama, Gemma and DeepSeek, GGUF import, local switching and routing | Broader discovery, GPT-OSS inference qualification and per-model runtime coverage |
| Studio | Desktop chat, local history, Basic and Power modes, Private Spaces, memory, Working Briefs, OCR and citations | Organizing many conversations, reusable assistants and reliable long-context recommendations |
| Performance | Benchmark My PC, Optimize My PC, measured presets, restore and paired comparisons | Qualification across hardware, workloads and days. New queue and Studio diagnostics are source work |
| Agents and developers | Projects, workflows, local MCP resources and read-only tools, OpenAI-compatible Chat Completions and Responses, Anthropic-compatible Messages | Scoped actions, broader client tests and dependable multi-agent coordination |
| Connectivity | Local API serving and optional external coding-client handoffs | Outbound commercial model providers and mixed local/cloud chat remain planned |
| Distribution | Windows desktop with embedded WebView2 and standalone CLI, CPU and CUDA paths, Vulkan engine support | Published Windows executables are unsigned. Physical AMD, Intel and everyday laptop coverage remains open |

See the [user guide](README.md) for available workflows, [technical guide](GUIDE.md) for commands and [evidence record](ROADMAP-EVIDENCE.md) for results and limitations. Architecture recognition alone does not establish that a model runs correctly.

## Next Windows iteration

**[Windows feature acceptance checks](WINDOWS-ACCEPTANCE.md)**

**Inference optimization, now in progress.** Make large models fast on 8–12 GiB GPUs without giving up quality. Every speedup must be lossless or clearly labelled and opt-in, and is measured with coding and tool-call pass rates beside tok/s.

1. **Large MoE models on 8 and 12 GiB.** [Re-measured on engine b13171](benchmarks/8-12-gib.md#re-measured-on-engine-b13171-december-18-2026): BenchLM's placement is now within 1% of llama.cpp's own placement for Qwen 3 30B-A3B and Qwen 2.5 Coder 7B, down from an 8–11% gap, with matching or better coding and tool results and up to 0.8 GiB less VRAM. [v0.36.0](ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360) loads RAM-resident experts into pinned memory, processing 12K-token prompts 34–39% faster on 8 and 12 GiB budgets and 20% faster on a full 16 GiB card with the same output, which closes the prefill gap. There was no spare memory to fill: the planner's estimate was within 0.45 GiB of measured use, and adding experts past it made Windows move memory into shared system memory and slowed prompts 3–20×. BenchLM now keeps 0.9 GiB free instead of 0.5. Next: repeat on more MoE models and physical 8 and 12 GiB cards.
2. **Lossless speedups.** [v0.37.0](ROADMAP-EVIDENCE.md#speculative-decoding-in-v0370) adds opt-in speculative decoding that reuses repeated text, with no extra model: 3.5–8.4× faster when a reply repeats the prompt, such as editing a pasted file, and within 4% otherwise, with each request's acceptance rate shown. A [small draft model](ROADMAP-EVIDENCE.md#draft-model-speculative-decoding) was measured and not adopted: on Qwen 3 30B-A3B it needed about 2.5 GiB more VRAM and slowed new text by 3–50%. Batch and expert-placement tuning that keeps results unchanged.
3. **Tool-calling reliability.** [v0.38.0](ROADMAP-EVIDENCE.md#tool-calling-suite-in-v0380) adds a 12-task OpenAI and Anthropic tool suite with repeated runs and pass rates, run by `benchlm-cli tool-suite` and by Compare profiles. [v0.39.0](ROADMAP-EVIDENCE.md#tool-calls-written-as-text-in-v0390) converts tool calls a model writes as text into real calls, raising Qwen 2.5 Coder 7B from 60% to 75% of suite runs. Next: report the suite in Benchmark My PC.
4. **Memory pressure and recovery.** [v0.36.1](ROADMAP-EVIDENCE.md#spill-warnings-in-v0361) stops counting experts copied into RAM as a shared-memory spill and warns that a nearly full GPU can make Windows move model data into slower shared memory. Next: Adapt when other apps take GPU memory or RAM, recover from out-of-memory errors without losing the conversation, and load very large models reliably.
5. **Newer MoE architectures.** Validate memory estimates for hybrid MoE families such as Qwen 3 Next before listing them as tested.
6. **Before/after-update check.** [v0.36.0](ROADMAP-EVIDENCE.md#benchmark-check-after-updates): Benchmark My PC compares a new run with the same setup measured on the earlier BenchLM version or engine build and flags a slowdown. [v0.40.0](ROADMAP-EVIDENCE.md#engine-updates-with-a-speed-check-in-v0400) measures a new llama.cpp build against the current one before switching and keeps the previous build for one-step rollback.

- [v0.41.0](ROADMAP-EVIDENCE.md#fallback-after-a-failed-first-start-in-v0410) offers to open the previous version when the desktop closes or fails before its first window loads after an automatic update.
- [v0.40.0](ROADMAP-EVIDENCE.md#engine-updates-with-a-speed-check-in-v0400) updates the llama.cpp engine only when the new build is measured to be no slower on your PC, and rolls back in one step, from Privacy & network or `benchlm-cli engine`.
- [v0.39.0](ROADMAP-EVIDENCE.md#tool-calls-written-as-text-in-v0390) turns tool calls written as text into real tool calls, streamed or not, and shows each recovery in API activity.
- [v0.38.0](ROADMAP-EVIDENCE.md#tool-calling-suite-in-v0380) adds a repeated 12-task tool-calling suite to the CLI and Compare profiles.
- [v0.37.0](ROADMAP-EVIDENCE.md#speculative-decoding-in-v0370) adds opt-in speculative decoding from repeated text, labelled Wording may vary, with the acceptance rate for each API request.
- [v0.36.1](ROADMAP-EVIDENCE.md#spill-warnings-in-v0361) fixes a false shared-memory warning on every launch that copied experts into RAM, and explains the spill risk in the GPU-memory-full warning.
- [v0.36.0](ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360) loads RAM-resident MoE experts into pinned memory when at least 4 GiB of RAM (or 15%) stays free, keeps 0.9 GiB of GPU memory free when filling a CUDA card with experts,, compares each benchmark with the same setup measured before an update and fixes a garbled separator in the Placement setting.
- [v0.35.0](ROADMAP-EVIDENCE.md#own-files-pinned-downloads-and-reasoning-in-v0350) recognizes every tensor format in the pinned engine, including NVFP4, and lets the engine decide on newer ones instead of blocking the file. Catalog downloads are pinned to Hub commits with recorded licenses. Stale temporary folders from forced closes are removed at startup and uninstall. An opt-in global reasoning control (off, or a 1K/4K/16K token cap) is labelled *Can change answers*; the default stays unrestricted. Next: a before/after-update benchmark check, complete rollback including the engine, and a storage view.
- [v0.34.0](ROADMAP-EVIDENCE.md#settings-in-effect-in-v0340) lists every engine setting in effect from the running command, labelled full quality, wording may vary or reduced precision, in Model settings, `benchlm-cli status` and `benchlm-cli plan`. The default profile is now named **Quality (lossless)**. The Monitor shows the running command instead of only the plan, and Studio names the running model correctly when it was started from a file.

- Discovery in v0.25.0 covers local recommendations and selected public, single-file text GGUFs. Extend coverage only after validating more model families, split downloads, license visibility, cancellation and recovery on constrained disks.
- v0.26.0 adds opt-in updates, signed checksums, a pre-activation startup check and a previous-version shortcut. A [live in-app update](ROADMAP-EVIDENCE.md#live-in-app-update-from-v0390-to-v0400) from published v0.39.0 to v0.40.0 installed byte-identical files and kept the previous version one shortcut away. Repeat on a clean Windows account. [v0.41.0](ROADMAP-EVIDENCE.md#fallback-after-a-failed-first-start-in-v0410) offers the previous version when an updated desktop fails before its first window loads. Next: test profile compatibility after data migrations.
- [v0.27.0](ROADMAP-EVIDENCE.md#adaptive-expert-placement-in-v0270) adapts expert placement and microbatch size on single-GPU CUDA systems. Repeat on more model families and under physical memory pressure. Compare adaptive placement, cache choices and CPU fallback with pinned baselines and retained accuracy failures.
- [v0.28.0](ROADMAP-EVIDENCE.md#experimental-amd-hip-engine-in-v0280) adds explicit experimental HIP setup on Windows x64 with a pinned ROCm engine and device probe before activation. Qualify Radeon HIP and shared memory on Ryzen AI Max, Arc Vulkan, older RTX cards and low-memory laptops with physical inference, cancellation and restart tests. Publish separate results by device.
- [v0.33.0](ROADMAP-EVIDENCE.md#model-discovery-in-v0330) reviews split GGUF sets, files in quantization folders and IQ and Unsloth dynamic quantizations, recommends one file per repository, labels architectures as tested or experimental and records each download's repository, revision, license and per-part SHA-256. Split 7B and 30B MoE files ran at the same speed as single files. Gemma 3, Qwen 3, Llama and gpt-oss Hub downloads ran on one RTX 5070 Ti. Qualify a live multi-part Hub download, more families and vision repositories.
- [v0.32.0](ROADMAP-EVIDENCE.md#acceleration-check-in-v0320) checks each GPU and the CPU on this PC with a real model: every layer on the device, a correct answer and measured speed, compared with the CPU. Unchecked adapters are labelled experimental. An optional pinned Vulkan engine reaches AMD, Intel and integrated GPUs beside a CUDA engine. Verified on one RTX 5070 Ti (CUDA and Vulkan), one integrated Radeon (Vulkan) and the CPU. Check discrete Radeon, Ryzen AI Max, Intel Arc and 4–8 GiB NVIDIA cards.
- [v0.31.0](ROADMAP-EVIDENCE.md#parallel-requests-in-v0310) runs two requests at once when both fit on the GPU with the full context each, and queues the rest fairly by client with bounded waits, 429 responses, cancellation and prompt-cache reset from a local-only requests list. Measured on one RTX 5070 Ti with one 7B model. Qualify more models, larger contexts, lower-memory GPUs and real client workloads before enabling more slots by default.
- [v0.30.0](ROADMAP-EVIDENCE.md#live-resource-monitor-in-v0300) shows 10-minute CPU, memory, GPU, temperature, power, context, queue and request-speed history with actionable warnings. Overhead and keyboard access were checked on one RTX 5070 Ti. Record physical AMD, Intel, integrated-GPU and laptop sensor coverage, and validate warnings against real memory spill and pressure.
- The [v0.29.0 connection center](ROADMAP-EVIDENCE.md#connect-to-benchlm-in-v0290) in Basic and Power provides current client configurations, authenticated protocol checks and completed external-request matching. Qualify real client versions and tasks, concurrent requests, cancellation isolation and optional Docker Desktop connectivity on Windows without exposing the service to the LAN.


**Windows first-use checks.** [v0.24.0](guide/start.md#upgrade-or-uninstall) adds an unsigned per-user installer and an optional starter draft. [Validation](ROADMAP-EVIDENCE.md#windows-installer) used isolated profiles and existing runtime files. Authenticode signing, full post-activation rollback and clean-machine checks remain open. Measure the path from download to a correct first reply on a clean Windows account, including the publisher warning, engine and model downloads, cancellation and resume. Repeat after a packaged upgrade and offline restart. Preserve user files and explicit settings. Report hands-on steps separately from download time.

**Client coverage.** [OpenCode 1.19.6](../examples/opencode/README.md) reached the packaged v0.23.2 loopback API with no tool calls. Verify authenticated requests, invalid keys and cancellation before offering a guided client setup. Keep arbitrary command execution out of the connectivity test.

**v0.23.2** improves [document citations](guide/files.md#check-a-citation) in Studio. [Packaged checks](ROADMAP-EVIDENCE.md#document-page-identifiers) cover two local models, two PDFs and questions spanning both documents.

**v0.23.1** brings the context planner directly to the Studio composer. [Plan a draft](GUIDE.md#plan-for-a-specific-request) and return to editing without starting a model. [Windows checks](ROADMAP-EVIDENCE.md#studio-draft-planning).

The [v0.23.0 same-model screen](benchmarks/placement-023.md) retained all 20 launches and found matching failures. Neither placement qualified. We still need physical laptop and lower-VRAM results.

**v0.23.0** includes [request-specific planning](GUIDE.md#plan-for-a-specific-request) to Studio, following the CLI and local API. The [13K comparison](ROADMAP-EVIDENCE.md#adaptive-context) tests the extra GPU layer under simulated pressure. Studio shares retrieval with Send for document passages, linked folders and selected memory. Manual overrides remain available. Studio previews model routing and estimates image costs. Other projector families, extreme aspect ratios and multi-day qualification remain open.

**Decision to resolve:** When is a shorter GPU-resident context preferable to keeping a longer context with CPU assistance?

The latest [desktop study](GUIDE.md#windows-desktop-responsiveness-study) found a large slowdown under simulated pressure. The [queue and Studio tests](GUIDE.md#why-a-local-reply-can-take-longer-to-start) found substantial delay with an occupied server slot but no consistent typing advantage from fewer threads. These tests leave long-document accuracy and recovery under pressure open.

1. **Predeclare a matched comparison.** Pin the model, engine, precision and reserve. Use the same hardware budget for full and hybrid plans. Compare 8K and 16K where both fit safely, with a short control, a shared document set and a separate task that needs the longer window.
2. **Check the answer before ranking speed.** Place evidence near the beginning, middle and end. Include conflicting facts, missing answers and page citations. Record truncation and tasks the shorter plan cannot accept. Never remove hard cases to create a win.
3. **Measure the whole interaction.** Separate launch, request preparation, queue, prefill, first visible text, decode and tested completion. Measure memory peaks, paging, typing, Stop-to-idle time and the next successful request. Repeat in reversed order and across days.
4. **Exercise recovery.** Cancel during ingestion and generation. Reopen Studio, verify the draft and prior working plan, then repeat offline. Compare explicit context choices with automatic recommendations.
5. **Make a bounded decision.** Recommend a shorter context only for workloads it can complete reliably. Show when the longer plan or a different model is needed. Keep the current estimate provisional if evidence is mixed.

**Done when** a second tester can replay a sanitized report, see both successes and losses, and verify that no conversation or document was silently shortened. Update the wizard, CLI and API together if the recommendation changes.

**Windows release status · 2026-12-15.** The [context study](GUIDE.md#reproduce-the-windows-context-study) separates capacity from answer quality and keeps unequal-reserve diagnostics separate. The [first FP16 screen](ROADMAP-EVIDENCE.md#windows-context-screen) found faster shared tasks at 8K, a missed citation and longer material only the 16K plan could accept. Keep the placement estimate provisional. Studio Stop releases the engine during prompt ingestion and keeps stopped replies honest in saved history. The [recovery check](ROADMAP-EVIDENCE.md#december-15--routed-process-reuse-source) covered a failed startup and restart with Offline Lock on. The [reef comparison](ROADMAP-EVIDENCE.md#reef-survey) found 30 formatting failures and six capacity limits. No plan won. The v0.18.3 [eclipse study](ROADMAP-EVIDENCE.md#eclipse-study) repeats the comparison with explicit raw JSON instructions and unchanged grading. The [packaged upgrade check](ROADMAP-EVIDENCE.md#packaged-upgrade) preserved the launch and chat. Next, repeat with unseen documents across days, test recovery on a physically disconnected network, and qualify smaller physical GPUs before changing defaults.

**Source follow-up.** Routed process reuse now requires the other launch options to match as well as effective context, reserve, profile and file identities. See the [regression scope and Hermes audit](ROADMAP-EVIDENCE.md#december-15--routed-process-reuse-source).

Invalid launch options and unavailable explicit files are rejected before stopping an active engine, and configuration updates use same-directory atomic replacement. Studio can restore a completed local launch after validating its artifacts, hardware and available memory; desktop restart can reopen it when preferences still match. See the [Windows recovery evidence](ROADMAP-EVIDENCE.md#december-15--routed-process-reuse-source). Wider model, hardware, power-loss and packaged upgrade checks remain open.

## Delivery order

| Priority | User outcome | Dependency |
| --- | --- | --- |
| Active · [1. Trust the recommendation](#1-trust-the-recommendation) | Know what this PC can sustain and undo a poor choice | Current Windows baseline |
| Next · [2. Find and install models](#2-find-and-install-models) | Discover a compatible model and recover from setup problems | Fit and evidence labels from 1 |
| Next · [3. Build a private assistant](#3-build-a-private-assistant) | Reuse instructions, knowledge and permissions across chats | Stable local model identities and context limits |
| Continuous · [4. Qualify Windows hardware](#4-qualify-windows-hardware) | Know which devices and packages have actually passed | Collect now, qualify each claim independently |
| Following · [5. Connect tools and clients](#5-connect-tools-and-clients) | Complete useful work with bounded authority | Assistant scopes, isolation and recovery |
| Following · [6. Coordinate models](#6-coordinate-models) | Compare answers and delegate work without exhausting the PC | Per-task evidence and resource limits |
| Later · [7. Connect remote providers](#7-connect-remote-providers) | Use authorized remote models alongside local ones | Explicit data boundaries and a complete offline path |

Windows reliability, privacy, accessibility and regression testing apply throughout. Work on discovery and assistants can begin as their prerequisites land. Cloud, distributed execution and preview platforms do not block a stable local Windows release.

### 1. Trust the recommendation

Connect **Detect my PC → Choose a task → Benchmark → Optimize → Apply → Verify → Restore** into one workflow.

- Compare stock auto-fit, the shipped plan and an independently tuned native baseline. Keep tuning fixtures separate from confirmation. Retain failures, retries, cancellations, cold starts and tuning cost. Report uncertainty across fresh sessions and separate days.
- Rank chat, programming, document analysis, reasoning, vision, offline research and agent work independently. Keep functional correctness, output format and completion separate. Continue investigating recurring prediction failures with new examples and counterbalanced prompts.
- Explain effective device placement, context, cache precision, CPU threads, batch sizes, memory reserve and any runtime fallback. Revalidate stale presets after model, runtime or hardware changes. Save the last working setup atomically.
- Distinguish advertised context, loadable context and reliable recall. Test growing conversations, cached follow-ups, scanned pages and multiple files. Warn before pressure becomes unsafe and offer a reversible alternative.

**Done when** an ordinary user can verify a change after restart, see why a faster candidate failed and restore a known working setup after an interrupted write or failed launch. Follow the [comparison protocol](ROADMAP-VALIDATION.md#comparison-protocol), [optimization checks](ROADMAP-VALIDATION.md#stage-2-transparent-optimization), [adaptive inference checks](ROADMAP-VALIDATION.md#stage-3-adaptive-inference) and [long-context tests](ROADMAP-VALIDATION.md#stage-5-long-context).

### 2. Find and install models

Build a model library that answers **“Will this run here, and which file should I choose?”** before a large download.

- Keep the curated catalog and local import. Add optional Hugging Face search, model cards, license and provenance details, revision pinning and compatible-file filtering. Keep installed models searchable offline.
- Recommend quantization, context and vision projectors using available RAM, VRAM, disk, task and backend. Detect split files, missing components, incompatible templates, duplicate weights and partial downloads. Support resume, repair and safe removal.
- Qualify GPT-OSS first, then evaluate additional families such as Mistral, Mixtral and Phi. Record the exact architecture, quantization, runtime, license, tool behavior and hardware tested. Do not run downloaded repository code to inspect a model.
- Extend Hardware Lookup with workload-specific results, sample counts, recency, confidence and conflict handling. Offer a field-level preview before any benchmark export.

**Done when** a first-time user can choose a compatible file, interrupt and resume its download, verify it, get a first answer, disconnect and relaunch. A corrupt file or unsupported model must produce an actionable explanation. See [hardware intelligence checks](ROADMAP-VALIDATION.md#stage-7-hardware-intelligence).

### 3. Build a private assistant

Give people an **Assistant Studio** built on the existing modes, Private Spaces and memory. Start with a local assistant that can be created without writing a system prompt.

- Create, preview, save, duplicate, edit and delete named assistants. Support instructions, personality, conversation starters, preferred and fallback models, generation settings and optional icons.
- Attach knowledge collections, define memory scope and retention, and select allowed tools. Keep permissions visible. Support local-only assistants even when remote providers are configured.
- Search, pin, organize, archive and branch conversations. Preserve which assistant version and model produced each reply. Keep simultaneous chat sessions independent when switching models.
- Add portable, versioned templates with a preview of requested permissions. Exclude secrets, private files, memory and credentials by default. Imported assistants start without tool or network grants.
- Improve OCR, source refresh, citation inspection and encrypted backup and restore for private workspaces.

**Done when** a user can build a tutor from course notes and a coding assistant from a repository, switch between them, restart offline and verify that neither can access the other’s private material. Test export, import, revocation and deletion.

### 4. Qualify Windows hardware

Prioritize a CPU-only 8 GB laptop, integrated graphics with 16 GB shared RAM and physical 4–8 GB GPUs. Follow with 12 GB cards and larger workstations. Track CPU fallback, NVIDIA CUDA, AMD and Intel Vulkan, Intel Arc and separate ROCm/HIP feasibility. Verify backend selection and actual acceleration on each claimed combination.

Measure clean installation, upgrades, offline setup, driver failure, storage pressure, AC and battery behavior, thermals, sustained performance and recovery. Record exact builds and drivers. Treat multi-GPU placement as experimental until per-device memory and failure handling are proven.

**Done per device** when the [physical qualification matrix](ROADMAP-VALIDATION.md#physical-qualification-matrix) links to a packaged install-to-answer run, a recovery test and a reproducible workload result. Keep untested rows visible.

### 5. Connect tools and clients

- Expand the local MCP connector into a permission manager. Support tool discovery, input preview, per-assistant grants, read-only defaults, revocation and reviewable history. Require confirmation before consequential actions.
- Give agents scoped folders, isolated worktrees, bounded runs, cancellation and reviewable changes. Preserve Windows AppContainer isolation for generated code. Stop safely if verification fails.
- Extend scheduled workflows, reusable skills and project automation with clear ownership and failure recovery. Test interrupted jobs, stale permissions and offline operation.
- Maintain OpenAI and Anthropic compatibility for local clients. Test streaming, tool IDs, malformed inputs, cancellation, authenticated access and concurrent requests. Preserve loopback defaults and existing integrations.

**Done when** a representative coding task passes executable tests through supported clients, denied actions stay denied, and a user can stop, inspect and undo work. Report first-attempt and eventual success using the [agent reliability suite](ROADMAP-VALIDATION.md#stage-6-agent-reliability).

### 6. Coordinate models

Extend Second Opinion into side-by-side comparison, review and synthesis. Start with sequential local execution on memory-limited PCs. Test concurrent loading only when the combined model, cache, workspace and desktop reserve fit. Show queue state, per-model timing and which model contributed each result.

Support manual selection, task-based routing and a user-approved handoff from a smaller model to a more capable one. Compare single-model and coordinated workflows on the same tasks, including failures, energy or resource cost where measurable, and time to a verified result.

**Done when** users can compare two models, cancel one independently, recover after memory pressure and inspect the handoff without losing work. Require evidence of a task benefit before enabling automatic coordination.

### 7. Connect remote providers

Start with explicitly configured local and self-hosted OpenAI-compatible endpoints. Then test hosted OpenAI-compatible services and provider-specific adapters. Candidate integrations include OpenAI, Anthropic, Gemini, Mistral, Groq, MiniMax and OpenRouter. Publish a capability matrix for each tested provider and model. A compatible API shape alone does not qualify an integration.

- Disable remote providers by default. Store credentials through the operating system. Support key rotation, revocation, usage reporting, spending limits and clear handling of missing price data.
- Identify the destination before sending. Preview outgoing history, instructions, attachments, memory and tool results. Keep local-only content excluded. Require explicit authorization to cross a provider boundary.
- Test revoked keys, outages, quota exhaustion, partial responses and attempts to bypass Offline Lock. Keep local chats usable through every failure. Never silently retry a private request with another provider.

**Done when** a user can compare an approved local and remote reply in one workspace, verify what left the PC, revoke access and continue offline. Verify the lock with network tests covering chat, tools, scheduled workflows and fallback paths.

## Windows release criteria

Define the supported scope of v1.0 from demonstrated user journeys. Record exclusions and open issues. Future capabilities can ship independently after meeting their own criteria.

- [ ] **First use.** Verify a clean Windows install, first local answer, offline restart, engine repair, model recovery and upgrade without losing chats, projects, models or profiles.
- [ ] **Trust.** Verify source and packaged isolation, loopback protections, privacy controls, sanitized exports, exact 17-package audit, dependency licenses and published checksums. Complete signing readiness and verify a signed installer and staged update rollback before declaring stable distribution.
- [ ] **Reliability.** Exercise overnight sessions, concurrent clients, cancellation under pressure and interrupted writes. Compare against agreed per-device budgets for correctness, memory, startup, responsiveness and sustained performance.
- [ ] **Usability.** Review Basic and Power on laptop displays, high DPI and large text. Test keyboard-only navigation, screen readers, focus recovery, readable errors and empty states. Verify the packaged screens and main interactions.
- [ ] **Distribution.** Match version, release notes, documentation, screenshots and binaries. Smoke-test downloaded assets independently. Publish only with explicit authorization.

## Long-term expansion

| Direction | Entry condition | Evidence required |
| --- | --- | --- |
| [Advanced inference](ROADMAP-VALIDATION.md#stage-8-advanced-inference) | A reproducible single-PC bottleneck | Evaluate CPU/GPU overlap, expert placement, speculative decoding, cache strategies and alternative backends individually. Keep only repeatable gains that preserve quality and recovery |
| [Distributed inference](ROADMAP-VALIDATION.md#stage-9-distributed-computing) | A stable local baseline and explicit peer consent | Authenticate peers, bound transfer and memory, test disconnects and distinguish capacity gains from speed gains |
| Cross-platform desktop | Explicit authorization to resume | Requalify macOS Apple Silicon with Metal and Linux x64 with CPU, CUDA and Vulkan. Verify packaging, signing where applicable, offline use, isolation and recovery independently |
| Voice and companion devices | Stable local permissions and recovery | Evaluate local speech, opt-in pairing, revocation, sync conflicts and idle cost. Assess Windows and Linux ARM64 separately |

## Maintaining this plan

For each iteration, identify the user outcome, run the [engineering checks](ROADMAP-VALIDATION.md#every-iteration), and update this roadmap in the same commit. Record scope as **Planned → Implemented → Validated → Released**. Mark blocked prerequisites explicitly. A source change, a physical result on one PC and a published package are separate milestones.

Keep the next decision and unresolved risks here. Put detailed measurements, failed attempts, build identifiers and replay instructions in linked evidence records. Keep private evidence local. The [engineering reference](ROADMAP-REFERENCE.md) preserves earlier designs and history. Its provisional version numbers do not set this schedule.
