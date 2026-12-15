# BenchLM roadmap

**December 14, 2026 · [v0.17.0 baseline](https://github.com/bryanbans/BenchLM/releases/tag/v0.17.0) · Next iteration — stages 1 and 2**

Help people run the most capable local model their PC can sustain. Start with CPU-only laptops, integrated graphics and 4–8 GB gaming GPUs. Make larger models useful on 8–12 GB cards without sacrificing the rest of the desktop.

**Detect my PC → Recommend a model → Optimize it → Prove the improvement → Start using it**

Measure success by how quickly the user gets a correct result while the computer stays responsive. A failed task, hidden quality change or exhausted memory budget disqualifies a speed win.

## Current platform priority

**Windows x64 first · December 14, 2026.** Focus on verified installation, sandbox isolation, packaged benchmark workers, offline recovery and reliable performance on everyday Windows hardware. Linux and macOS work is paused. The [preview handoff](PLATFORM-VALIDATION.md#resume-the-previews) records passing jobs, the cancelled Mac queue, exact resume commands and the remaining physical tests. Ubuntu passed source and package checks at 1032973. The last passing Mac source and DMG checkpoints were f9ae330 and eef0dcc respectively.

## Delivery order

This is the active plan. Stage numbers describe dependencies and investment order. Work can overlap. Collect physical measurements from day one and continue improving Studio, workspace features and integrations throughout. The [engineering reference](ROADMAP-REFERENCE.md) preserves prior decisions, architecture, release procedures and detailed future designs.

| Stage | User outcome | Starting point | Depends on |
| --- | --- | --- | --- |
| [1. Verified performance](#stage-1-verified-performance) | Know whether a change helped | Short probes, sustained runs and local history shipped | Start now |
| [2. Transparent optimization](#stage-2-transparent-optimization) | Understand and undo every trade-off | Profiles and restore available | Start with 1 |
| [3. Adaptive inference](#stage-3-adaptive-inference) | Get a fast, stable plan automatically | Placement comparison and planner available | 1–2 |
| [4. Budget hardware validation](#stage-4-budget-hardware-validation) | Install and run on a real everyday PC | Physical coverage incomplete | Collect now, qualify after 3 |
| [5. Long context](#stage-5-long-context) | Know how much material the model can use | Short tuning trials and limited recall evidence | 1–4 per device |
| [6. Agent reliability](#stage-6-agent-reliability) | Complete real coding and tool tasks | Two API families available | Reproduce failures in 1, extend through 5 |
| [7. Hardware intelligence](#stage-7-hardware-intelligence) | Pick a model using trustworthy results | Lookup, recommendations and exports available | 1–6 per workload |
| [8. Advanced inference](#stage-8-advanced-inference) | Accelerate workloads with measured bottlenecks | Research planned | Profile in 3, qualify with 4–6 |
| [9. Distributed computing](#stage-9-distributed-computing) | Use a second PC when it helps | Optional experiment | Stable single-PC baseline |

Track each deliverable as **Planned → Implemented → Validated → Released**, with **Blocked** for missing prerequisites. Record the commit, test report, supported hardware, limitations and next action here as work lands. A completed stage can have a narrower validated scope than the full matrix. List every uncovered row explicitly and keep its validation task open.

## First iteration

Deliver one complete before-and-after comparison through the existing Benchmark My PC and Optimize My PC flows. Keep changes small enough to verify and publish independently.

- [ ] **1A · Capture the baseline.** Audit timing in `calibrate.py`, placement in `placement.py` and saved runs. Add a versioned result with a run ID, effective launch settings, workload identity, timing events and outcome. Read legacy history without inventing missing values.
- [ ] **2A · Show what ran.** Share an effective-settings view across Studio and CLI. Compare requested and actual settings after startup, including retries. Label existing short checks as screening. Replace “Best Quality” with a description of the current context and precision preference until measured quality supports ranking.
- [ ] **1B · Prove the comparison.** Run the same installed GGUF with stock auto-fit and the shipped plan. Test a dense model and a routed-expert model. Replay deterministic fixtures for ties, slowdowns, failure, cancellation, missing metrics and dissimilar runs. Preserve raw timings locally.
- [ ] **1C · Reproduce the tool failure.** Convert the [historical Anthropic round-trip miss](benchmarks/8-12-gib.md) into a fixture. Trace template, streaming events, tool IDs and finish reason. Fix confirmed adapter defects and distinguish model failures. Run the OpenAI equivalent as a control.
- [ ] **2B · Close the loop.** Show baseline, candidate, correctness, memory and uncertainty together. Apply a passing candidate, restart, verify the active plan and restore the prior one. A failed or cancelled test must leave the prior configuration usable.

**Exit evidence** — A new user completes setup, sees a real comparison and can reproduce or undo it after restart. Include a case where the faster option loses on correctness. Record physical hardware still outstanding. This first slice does not certify general answer quality.

### December 14 · First iteration evidence (v0.17.0)

Implementation commit [d2173fe](https://github.com/bryanbans/BenchLM/commit/d2173fe). The scope below is narrower than the stage exit criteria.

| Item | Status and evidence | Next validation |
| --- | --- | --- |
| 1A | Implemented for Studio chat history and local paired screening. Versioned launch and stream events separate reasoning onset, visible text and completion. Legacy records retain unknown fields. | Extend failed-start and retry traces to all benchmark paths. |
| 2A | Implemented for screening. Studio and CLI share final process flags. Logged offload can be unavailable. Older quality presets map to Context & Precision. | Verify backend-resolved defaults, Vulkan fallback and retry presentation in normal chat. |
| 1B | Screened dense and routed weights on one Windows CUDA desktop. See measurements below. Deterministic tests cover ties, losses, missing metrics, mismatches, interruptions and a faster candidate that fails correctness. | Repeat independent batch searches across days, verify backend-resolved defaults and measure paging and responsiveness. |
| 1C | Historical 7B record lacks final text and stop reason. Synthetic replay separates a summary miss from a protocol error. Current 7B Anthropic SSE passed with tool_use then end_turn at 16,384 context. OpenAI made two calls and edited the file, but isolated grading did not pass. | Replay b13041 with a working isolated grader. Root cause remains open. |
| 2B | Validated a narrow restore path. Applied passing 7B coding presets with 0 and 0.5 GiB reserves. Reopened Studio and restored 0 through history. Checked responsive results and raw timing disclosure in Edge. | Test interrupted writes, automatic recovery after failed launches, projector models and a clean packaged setup. |

**1B, 2A and 3 · Queue attribution, live Studio interaction and placement cost (0.18.0.dev0)**

[Reproduction commands](GUIDE.md#why-a-local-reply-can-take-longer-to-start) · Windows 11, Ryzen 7 7800X3D, RTX 5070 Ti 16 GB, Qwen2.5 Coder 7B Q4_K_M, b13171, 2048 context, f16. The published Windows release remains v0.17.0.

**Request timing** · Three synthetic runs, each with six free and six deliberately blocked requests plus warm-up and blockers. Free-slot median post-to-slot times ranged from 0.204 to 0.244 ms across runs. Occupied medians ranged from 628.247 to 653.558 ms. The final run recorded 0.040 vs 0.028 ms preparation, 15.875 vs 15.865 ms server prompt time and 29.922 vs 680.879 ms to visible content. Slot contention explains most of this induced difference. Neither preparation nor the free queue explains all the earlier idle variation. The HTTP header interval overlaps server work. Debug tracing runs only in this diagnostic.

**Studio** · After an initial focus timeout, two complete four-launch runs reversed the configuration order in headless Edge 159. Four and eight threads were tested with full placement and a simulated 12 GiB reserve (two or three of 28 layers on GPU). Across launches, input-to-second-frame p95 was 31.3–32.3 ms idle and 30.0–32.5 ms streaming. Streaming frame gap p95 was 16.8–17.0 ms. All eight drafts survived Stop. These short samples do not establish a thread advantage, physical input latency or performance under actual VRAM exhaustion.

**Recommendation** · For automatic Quality on dense discrete CUDA models, test a shorter full-GPU context before accepting hybrid placement. Preserve at least 4K and half the default window, cache precision, explicit limits and reserve. Setup explains the trade-off. A simulated 6.2 GiB free on this card changed 7B from hybrid at 16K to full GPU at 8K. This is a fit estimate. Next, validate the context trade-off with long-document accuracy and repeat Studio measurements on smaller physical GPUs.

**1B and 3 · Windows message delivery, first-token delay and allocation recovery (source)**

[Desktop study](GUIDE.md#windows-desktop-responsiveness-study) samples a private Win32 message queue at idle and during timed replies. It separates the server’s prompt duration from client first stream data, first generated content and visible text. Each fresh launch checks free memory and applies a temporary reserve only during the simulated phase. The study does not change presets.

**Window of evidence** · Windows 11, Ryzen 7 7800X3D, RTX 5070 Ti 16 GB, Qwen2.5 Coder 7B Q4_K_M, CUDA b13171, 2048 context, f16. A development pilot exercised all six launches. Two v2 studies reversed thread and prompt order relative to each other, with 12 launches and 96 timed 80-token replies in total. Each cell below is the median of 16 requests at the specified prompt length. The 3.36 GiB planning budget is simulated. The GPU hardware stayed the same.

| Phase | Planned GPU layers | First token, 46 tokens | Server prompt, 46 tokens | First token, 1408 tokens | Server prompt, 1408 tokens | Long decode |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 28/28 | 37.65 ms | 15.76 ms | 204.95 ms | 188.86 ms | 148.16 tok/s |
| Simulated pressure | 15/28 | 155.75 ms | 132.04 ms | 329.55 ms | 313.77 ms | 21.41 tok/s |
| Recovery | 28/28 | 31.80 ms | 15.63 ms | 203.25 ms | 188.80 ms | 148.50 tok/s |

**Interpretation** · The additional wait under hybrid placement tracked longer prompt processing. On short baseline prompts, server time ranged from 15.09 to 16.67 ms while first content ranged from 20.7 to 55.1 ms. The first stream event preceded content by at most 0.1 ms across timed replies. The variable remainder could include server scheduling, transport and client work. Runtime layer counters were unavailable. Launch flags matched the plans, and hybrid batch flags also differed. Peak system VRAM fell from 5.83–6.29 GiB to 4.52–4.98 GiB, then returned to 5.81–6.13 GiB.

Idle queue dispatch p95 was 0.086–0.106 ms. In the simulated phase it was 0.114 and 0.131 ms with four threads versus 0.205 and 0.200 ms with eight. No sample gaps exceeded 50 ms. Timer cadence varied and the queue does not measure perceived typing delay or rendering. Fact lookup passed and arithmetic missed in every launch. Keep these timings diagnostic. Next, instrument request setup and server queue time separately, validate actual Studio interaction delay and repeat under physical memory contention before changing automatic placement.

**1B, 2A and 3 · Thread selection and equivalent coding examples (Windows source)**

Balanced tests a reduced thread count even for GPU-only placement. For the same model, context, cache, placement and reserve, it favors fewer threads when estimated 80-token times are within 2% and their sample ranges overlap. This heuristic aims to leave CPU capacity available. The message probe above provides initial scheduling evidence. End-to-end Studio responsiveness remains open. Recommendations explain the three-reply range and reject inconsistent sample medians or recorded RAM headroom below 1.5 GiB. A short screen remains provisional.

**Thread investigation** · The previous seed 310 and 311 searches reversed the four versus 16 thread ordering at batch 1024/512. The new `native-executable-v2` study repeats the whole grid three times in shuffled order, requires three eligible launches and ranks by median launch time. A speed recommendation also requires the selected setting’s launch medians to be strictly faster than every competing eligible range.

Windows 11, Ryzen 7 7800X3D, RTX 5070 Ti 16 GB, CUDA b13171, Qwen2.5 Coder 7B Q4_K_M, 8192 context, f16, seed 412. All nine settings qualified. Across 27 native launches, the leaders used four, four and 16 threads respectively, all at 1024/512. Four threads won overall (719.7 ms), overlapping eight (728.1 ms). At that batch, four versus 16 first-token medians were 190.3 vs 205.6, 189.3 vs 210.9 and 200.8 vs 192.0 ms. The ordering reversed with first-token delay. These measurements cannot identify a hardware cause or a stable thread optimum.

**Confirmation** · Search took 158.875 s versus 57.734 s in the earlier single-round study. Total time was 496.094 s. Six fresh sessions, 30 pairs, native 749.80 ms vs eight-thread Balanced 760.35 ms. Paired native minus BenchLM median −7.90 ms, 95% timing interval −15.90 to +19.00 ms. Selection uncertainty and accuracy failures each block a speed recommendation.

Both sides passed 90/210 strict checks. All 30 functions per side passed behavior and missed formatting. New input values preserved the stable-sort and replace-once failures in all six sessions. The negative-slice example contained the expected fragment with extra text each time, insufficient to establish correctness. Rewording still recovered Shared list in 6/6 sessions per side. Default argument passed every variant. Next, separate first-token variation from decode variation across days and counterbalance prompt order on a wider set of examples.

**1B and 2A · Executable native confirmation and prompt sensitivity (Windows source)**

`--native-study 6 --batch-study --paired-task coding --execute-checks` adds five AppContainer-graded functions and ten controlled variants to the 15 held-out predictions per side. The native search never sees these tasks. The `native-executable-v1` review checks the fixture digest, token limits, isolation mechanism and grading evidence. All 30 checks count. See the [source command and interpretation](GUIDE.md#local-placement-screening).

**Physical check** · Windows 11, RTX 5070 Ti 16 GB, Qwen2.5 Coder 7B Q4_K_M, CUDA b13171, 8192 context, f16, order seed 311. All nine native settings qualified. Search took 57.734 s and selected four threads, batch 1024, microbatch 512 against the eight-thread Balanced preset. The two lowest medians differed by 10.5 ms with overlapping ranges. Six consecutive fresh sessions (30 pairs) took 391.828 s including search. Native median 749.75 ms, BenchLM 755.20 ms. Paired native minus BenchLM median −5.70 ms, 95% timing interval −21.00 to +3.50 ms. All sessions missed accuracy checks. No speed or parity conclusion.

**What changed with the prompt** · Both configurations passed 84/180 strict checks. Each passed 66/90 original predictions and 30/30 function behavior tests, with every function fenced. Changing “Return only the printed output” to “Reply with exactly what appears on stdout” recovered Shared list from 0/6 to 6/6 per side. Spacing alone recovered none. Stable sort, Negative index and Replace once stayed at 0/6 for all three prompts. Default argument stayed at 6/6 throughout. These repeated deterministic requests show sensitivity on one example. They do not explain the remaining failures.

**Attempt history** · Development seed 310 selected 16 native threads and saved six sessions before summary generation failed on a misplaced control. The failed export remains separate. The corrected run above started from a fresh search. Next, counterbalance prompt order, test new examples of the same operations and repeat tuning across days before relying on the selected settings.

**1B and 2A · Executable paired coding screen (Windows source)**

The opt-in `--execute-checks` screen adds five isolated Python tasks to ten strict predictions. Verified AppContainer grading separates normal completion, Markdown fences and behavior. Unverified results and misses block speed recommendations. The original native study remains a separate protocol.

Two five-pair Windows CUDA screens on the RTX 5070 Ti used Qwen2.5 Coder 7B Q4_K_M, b13171, seed 42 and 2048 context. Stock and default BenchLM both scored 9/15 each time. All five functions passed behavior per side but all were fenced. Replace once also missed. Stock versus BenchLM warm medians were 557.1 vs 566.2 ms and 548.5 vs 553.0 ms. These development checks establish neither a speed advantage nor parity.

The packaged study's four recurring mismatches have correct Python targets (Negative index `hLM`, Replace once `xba`, Shared list `2`, Stable sort `B`). Redacted results leave their cause unresolved. Next, test equivalent prompt variants separately and extend independent native confirmation with versioned executable checks.

**1B and 2A · Independent batch tuning and coding validation (source)**

The [batch study](GUIDE.md#independently-tuned-native-comparisons) searches native threads, logical batch and physical microbatch with longer inputs. A local audit rechecks the selected trial and confirmation flags. The coding screen retains all ten original questions and adds five Python checks. Responses must match case and output format. Generated text is never executed.

Windows 11, Ryzen 7 7800X3D, 64 GiB RAM, RTX 5070 Ti 16 GiB, b13171, Qwen2.5 Coder 7B Q4_K_M, Balanced coding preset, 8192 context, FP16 cache and 0.5 GiB requested reserve. Seed 240 tested three replies at each setting on a 1,406-token input. Warm medians in milliseconds follow.

| Native threads | Inherited batch | 512 / 128 | 1024 / 512 |
|---:|---:|---:|---:|
| 4 | 734.7 | 784.3 | 729.8 |
| 8 | 753.0 | 772.8 | 737.0 |
| 16 | 738.1 | 782.9 | 732.8 |

All nine trials qualified. The two fastest ranges overlapped. The four-thread selection with 1024 / 512 was frozen before comparing it to the eight-thread preset with omitted batch flags. These results cannot isolate the effect of batching alone.

Six consecutive fresh sessions (seeds 241–246, five pairs each) used a held-out 1,412-token input and 80 generated tokens. Median session times were 736.15 ms native and 743.25 ms BenchLM. The median paired difference (native minus BenchLM) was −1.85 ms, MAD 5.8 ms. The nominal 95% interval [−15.0, +8.4] ms includes zero. Both sides passed 66/90, with the same four mismatches in all sessions (Shared list, Stable sort, Negative index, Replace once). No accuracy-qualified recommendation. Development activity continued during these runs. The final CLI summary and launch audit were replayed against the recorded events.

Next, repeat the full search on separate days and add independent, executable coding tasks with verified isolation. Preserve these cases for regression checks. Physical CPU-only and smaller GPU results remain open.

**1B · Independent native thread tuning and six-session confirmation (source)**

The [CLI study](GUIDE.md#independently-tuned-native-comparisons) separates selection from confirmation. A development harness ran the study worker on Windows 11, Ryzen 7 7800X3D, 64 GiB RAM, RTX 5070 Ti 16 GiB, llama-server b13171. Qwen2.5 Coder 7B Q4_K_M used the Balanced coding preset, 8192 context, FP16 cache and 0.5 GiB requested reserve. Seed 180 selected the native test order. Native auto-fit warm medians over three replies were 541.0 ms at eight threads, 554.9 at sixteen and 553.4 at four. All qualified. Native retained eight threads for confirmation, matching the saved preset.

Six consecutive fresh processes (seeds 181–186) each ran five randomized pairs on a held-out 80-token queue prompt. The session medians of native minus BenchLM milliseconds were −1.7, +8.6, +3.0, +0.8, −6.8 and −5.8. The median was **−0.45 ms**, MAD 4.4 ms. The nominal two-sided 95% timing interval **[−6.8, +8.6] ms** includes zero. Both sides scored 54/60, missing Replace once every session. No accuracy-qualified interval or speed recommendation. Repeated questions and shared desktop conditions limit inference. A separate runtime-pin rejection check ran during the fifth session. No sessions were dropped.

The follow-up batch study above retained the original misses and added five unseen questions. Cross-day testing remains open.

**1B and 2A · Replayable placement comparisons (source)**

The CLI can compare native llama.cpp auto-fit with a fixed plan, configured placement or a saved recommendation. Studio can check a saved preset directly. The [protocol](GUIDE.md#local-placement-screening) records fixture and runtime hashes, balanced launch order, timing dispersion and tuning provenance. Matched preset cards show the latest check results. Misses block speed conclusions.

Development runs on one Windows RTX 5070 Ti 16 GiB desktop with b13171, Q4_K_M, eight threads, FP16 KV and order seed 42. Each row covers five pairs. Warm times exclude loading. MAD denotes median absolute deviation. Background activity varied.

| Model and task | Candidate | Native median (MAD) | BenchLM median (MAD) | Exact checks per side |
|---|---|---:|---:|---|
| Qwen2.5 Coder 7B, coding, 8192 tokens | Saved Balanced, 0.5 GiB reserve | 567.5 (4.6) ms | 546.4 (0.3) ms | 9/10, both missed Replace once |
| Qwen3 30B A3B, chat, 2048 tokens | Fixed planner | 933.6 (14.4) ms | 897.7 (7.5) ms | 6/10, both missed Arithmetic, Spare seats, Elapsed time and Parcel filter |

The 7B preset had passed both tuning checks. The ten new Python questions exposed a miss. A second 7B Balanced screen in Studio (seed 3771113627) repeated the same miss on both sides and reversed the timing order. Native median was 547.7 ms (MAD 2.7), BenchLM 558.9 ms (MAD 5.1). None of these runs qualifies for a speed claim. These runs isolate placement under shared settings. The follow-up study adds native thread tuning. Physical testing on other hardware remains open.

**Measured screening** · RTX 5070 Ti 16 GiB, installed llama-server b13171, Q4_K_M weights, 2,048 context, FP16 KV, eight threads. Each row gives median warm 80-token reply time over five randomized pairs. Checks count two short answers per launch. Times exclude startup. These development runs overlap other desktop work and are excluded from the public matched dataset.

| Run | Stock auto-fit | BenchLM default | Checks per arm |
| --- | ---: | ---: | ---: |
| Qwen2.5 Coder 7B, initial | 562.1 ms | 553.2 ms | 5/10 |
| Qwen2.5 Coder 7B, CLI repeat | 549.6 ms | 553.1 ms | 5/10 |
| Qwen2.5 Coder 7B, Studio repeat | 563.3 ms | 555.4 ms | 5/10 |
| Qwen3 30B A3B, initial | 958.3 ms | 980.5 ms | 5/10 |

Both policies missed arithmetic. No winner qualifies. CPU-only laptops, integrated graphics and physical 4, 6, 8, 10 and 12 GiB GPUs remain untested in this iteration. See the [screening protocol](GUIDE.md#local-placement-screening).

**Windows source tests** · 214 discovered, 209 passed, two skipped, two failures and one error. The three unsuccessful cases also failed on unchanged faf84df in the same environment. AppContainer could not start its source-mode grading worker. Isolation requirements remain unchanged.

### December 14 · Distinct checks and session evidence (v0.17.0)

**1B and 2A · Implemented** in **Measure ten distinct placement checks and bound session comparisons**. Workload `chat-placement-v2` retains both tuning controls and adds eight held-out checks. Studio separates warm reply latency from time to correct completion, shows time spent on misses and flags low sampled RAM. Per-check results identify extra text, truncation and mismatches without retaining replies. Legacy v1 screens remain separate. The [interval protocol](GUIDE.md#local-placement-screening) counts repeated runs within a session once.

**Measured** on the same RTX 5070 Ti desktop with b13171, 2,048 context, FP16 KV and eight threads. Medians are milliseconds. Each cell lists stock then BenchLM. These exploratory runs overlap desktop activity.

| Run | Warm reply | Correct checks only | Passed | Minimum available RAM (GiB) |
| --- | ---: | ---: | ---: | ---: |
| Qwen2.5 Coder 7B CLI | 562.2 / 549.9 | 100.4 / 101.0 | 9/10 each | 45.3 / 45.3 |
| Qwen2.5 Coder 7B Studio | 555.6 / 558.1 | 99.6 / 101.0 | 9/10 each | 44.8 / 44.7 |
| Qwen3 30B A3B CLI | 944.6 / 950.6 | 660.0 / 663.55 | 6/10 each | 33.0 / 33.0 |

No qualifying winner. Both 7B policies missed arithmetic. In a separate 30B replay, arithmetic, spare seats and parcel filtering ended with the expected result plus extra text. Elapsed time hit the 32-token limit. Exact-answer requirements remain unchanged. The new scores use different questions from v1 and cannot demonstrate a quality gain.

**Validation** · 219 Windows source tests, 214 passed, two skipped and the same three source AppContainer issues as the first iteration. Edge desktop and narrow layouts exercised with a live 7B run. The session interval has deterministic test coverage only. No physical session series qualifies yet. Next, separate semantic correctness from output-format compliance on held-out tasks and measure paging and UI delay. Physical budget hardware coverage, independent tuning, fixed planner controls and the historical tool failure remain open.

### December 14 · Source isolation and test coverage (v0.17.0)

**1C follow-up · Windows source validated** in **Launch AppContainer workers directly from Windows virtual environments and run full source CI**. On this Windows 11 desktop the base Python 3.12 interpreter passed the isolation probe while the virtual environment launcher failed to start its child. Starting the base interpreter directly inside the same single-process job restored live grading. The worker no longer needs a read grant on the virtual environment. The packaged worker path is unchanged.

- All 223 tests passed locally in the Windows build environment with zero skips. The isolation probe verified that network and user files were blocked. This supersedes the earlier source failures for this environment.
- Both live tool checks passed with Qwen2.5 Coder 7B, 16,384 context, FP16 KV and b13171. OpenAI made two tool calls and passed the isolated edit assertion. Anthropic emitted tool_use then end_turn and passed the summary check. The earlier b13041 failure still needs a matched replay.
- Full discovery now runs in a separate [source test matrix](https://github.com/bryanbans/BenchLM/actions/workflows/tests.yml). Windows requires verified isolation. On POSIX, unavailable live isolation is reported as a skip. Portable checks still exercise withheld assertions, archive redaction and refusal to execute. Preview package restrictions remain in force.
- Keep same-model performance evidence separate from cross-model coding examples. The v2 screening results above still show no qualifying speed win. Next, repeat the native comparison on physical everyday hardware and separate semantic accuracy from format compliance.

**Portability follow-up · Keep Offline Lock independent of hostname resolution**. The first hosted Windows and Ubuntu source suites passed. On macOS, a request enabling Offline Lock and Private Session timed out. The locked snapshot now skips network detection entirely. Unlocked macOS checks local interface addresses with a one-second timeout. An unavailable reading stays unknown. All 225 Windows source tests passed locally, including the new no-lookup and interface tests. Toggling the lock in Studio was verified in Edge. The original timeout alone does not establish its root cause.

## Stage 1. Verified performance

**Decision to enable** — Which configuration finishes this workload correctly and consistently on this PC?

### Comparison protocol

1. Maintain three comparison paths. Run pinned stock `llama-server --fit on`, the actual BenchLM default including placement selection, and an independently tuned supported configuration. Save the fixed planner result separately for diagnosis. Keep exploratory comparisons outside the public dataset until reproducible.
2. Match model and projector hashes, quantization, runtime build where possible, tokenizer, template, input tokens, output limits, context, sampling, seed, reasoning, cache state and task revision. Record the variable under test. Separate identical-artifact trials from best-available solutions to the same task when formats or models differ.
3. Capture CPU, memory configuration, GPU and dedicated/shared memory, driver, OS, backend, power mode, free resources and thermal conditions where available. Separate cold load, warm inference, cached prefixes and fresh prompts. Record tuning time and how many uses recover that cost.
4. Use identical warm-up, randomize paired order and start with five pairs per configuration for screening. Repeat across sessions for claims. Report sample counts, medians, dispersion and paired 95% confidence intervals. Gather enough observations for tail latency and accuracy bounds. Mark sparse or overlapping decision ranges inconclusive.
5. Keep Quick, one-minute and five-minute checks approachable. Add a deeper opt-in suite and overnight release soak. Compare early, middle and final windows at fixed workload. Record timeouts, crashes, retries and cancellations separately. Preserve failures in denominators and show time spent on failed attempts.
6. Version task fixtures for conversation, arithmetic, structured output, coding, tool use, retrieval, citations, vision and reasoning. Prefer executable checks, exact fields and verified references. Use blinded review with a published rubric for open answers. Hold out tasks from tuning and rerun winners on unseen cases.

### Measurements and decision rules

Time load, prompt evaluation, first generated token including reasoning, first visible answer, generation and end-to-end completion including retries. Show prefill and decode separately in tokens/s. For tools use time to the first valid action and final verified result. Report completion rate alongside time to correct completion. Track peak host RAM, VRAM, paging, model disk reads, UI input delay and cancellation latency. Show unavailable counters as unknown.

| Measure | Proposed engineering target | How to decide |
| --- | --- | --- |
| Fully GPU-resident decode | At least 95% of fastest matched reference | Compare warm decode at equal context and output work |
| Dense CPU/GPU split | Match or exceed reference | Require throughput ratio ≥1 and check prompt processing separately |
| Large mixture-of-experts (MoE) | Reach parity, then ≥10% faster | Track ratios ≥1.00 and ≥1.10 separately for each model and budget |
| Correctness | Preserve quality in recommended modes | Predeclare acceptable loss per suite before testing, initially zero critical failures and at most 2 percentage points on aggregate pass rate |
| Supported tool workflows | ≥95% complete successfully | Score whole scenarios per model, API and suite version |
| Sustained generation | <5% decline | Compare final and initial warm windows with stable power and temperature |
| Memory | Zero unexpected disk spill | Exclude initial load, distinguish paging from normal file access, enforce declared limits |
| User experience | No regression in task time or responsiveness | Establish per-device startup, visible-answer, p95 interaction and cancellation budgets in stage 4 |

These are targets, not measured results. Use the confidence bound on the unfavorable side for performance and quality claims. Choose the fastest valid reference on separate screening runs, then confirm on fresh trials. Never average away a failing hardware tier. Report a speed gain with slower task completion as a trade-off. Do not promote a winner with unresolved correctness, memory or stability failures.

**Exit evidence** — A second tester can replay the protocol from a sanitized report and identify what changed, which tasks passed and why a winner was selected or withheld.

## Stage 2. Transparent optimization

**Decision to enable** — What will change if I apply this plan?

| Mode | Contract |
| --- | --- |
| Reference | Keep the selected weights, standard template and intended sampling. Use FP16 KV where supported, all model-selected experts and no approximate shortcuts. Explain incompatibilities before launch. |
| Balanced | Prefer verified improvements. Show any precision change and its measured effect. Keep unverified options out of automatic selection. |
| Maximum Speed | Allow explicitly accepted trade-offs within hard memory and stability limits. Show accuracy losses and incomplete checks before applying. |
| Custom | Expose supported settings, validate combinations, save a named profile and offer reset. |

- [ ] Align `runtime_profiles.py`, `optimize.py`, `engine.py`, Studio, CLI and API behavior. Distinguish the user's objective from the actual runtime settings. Migrate saved profiles without silently changing behavior.
- [ ] Show model file, backend, layers, expert policy, effective context, K/V precision, attention, threads, batches, sampling, reasoning, draft model, prompt template and output limits. Explain unsupported options, fallback reasons and expected resource costs.
- [ ] Preserve instructions and model defaults unless explicitly changed. Never inject answer steering, silently skip routed experts or force greedy decoding in normal chat. Identify benchmark-only overrides. Surface truncation, stop reason and remaining context.
- [ ] Basic shows speed, first answer, quality checks, memory headroom and a plain-language recommendation. Power expands the exact settings and measured differences. Offer Compare, Apply, Retest and Restore in both paths.
- [ ] Save the last working configuration atomically. Recheck hardware, file hashes, runtime and available memory before reuse. Recover from startup failure, invalid profiles, interrupted writes and stale results.

**Exit evidence** — Compare the actual server request and launch arguments with the displayed plan for each mode, including unsupported Vulkan cache precision and insufficient Reference memory. Test restore after a crash and verify that explicit user choices survive a restart.

## Stage 3. Adaptive inference

**Decision to enable** — Where should this model run, given the memory and bandwidth available right now?

- [ ] Extend `hardware.py` and `planner.py` with measured host bandwidth, available memory, per-device budgets and a desktop reserve. Count shared graphics allocations once. Account for weights, projector, KV growth, compute buffers, context, concurrent slots and transient loading peaks.
- [ ] Validate standard and split GGUF imports, architecture, tensor metadata, required projector, template and engine support. Explain the failing component and offer a compatible managed runtime or model. Keep standard file import available without repacking or a custom build.
- [ ] Preflight candidate memory, then time a bounded shortlist. Include native auto-fit, current planner and last verified winner. Reuse measurements only for matching hardware, model, backend, task and settings. Let the user skip calibration.
- [ ] Detect pressure during generation. Warn before unsafe growth, allow cancellation, and offer a smaller context, model or approved precision. Avoid silent changes mid-conversation. Distinguish predicted risk from observed spill.

| Condition | Execution strategy | Required comparison |
| --- | --- | --- |
| Fits with reserve | Full GPU offload, avoid redundant transfers and disk streaming | Native full offload, cold and warm |
| Narrowly exceeds VRAM | Compare context, supported KV precision, flash attention and layer split | Same prompt and required answer room |
| Dense hybrid | Tune CPU threads, layer count, batch and microbatch against measured bandwidth | Prefill and decode separately, including desktop load |
| Large MoE | Compare contiguous expert placement, native fit and CPU/GPU overlap where supported | Active experts, transfer stalls, VRAM and task time |
| CPU or integrated GPU | Compare CPU-only and supported acceleration using one system memory budget | Include idle desktop and ordinary background activity |
| Insufficient RAM | Decline unsafe launches, explain the shortfall and offer a feasible alternative | Inject low-memory and unknown-heap conditions |

**Exit evidence** — Publish controlled dense and MoE comparisons, including losses. Recheck the historical placement gap using the current engine. Reject settings that exceed the requested budget even when faster. Send repeatable engine-level stalls to stage 8 with a trace and a minimal reproduction.

## Stage 4. Budget hardware validation

**Decision to enable** — Can a first-time user install, tune and use BenchLM on this class of PC?

### Windows release evidence · v0.17.0

The extracted Windows x64 ZIP passed the dependency and license audit, archive integrity check and SHA-256 comparison. Both executables are unsigned. The packaged CLI reported 0.17.0, verified AppContainer network and user-file isolation and rejected an incorrect runtime digest in a separate study worker. The desktop executable installed the b13269 CPU engine in a temporary home and generated “OK” with the checksum-verified Qwen2.5 0.5B model and zero GPU layers.

Studio served by the extracted CLI completed the five-pair Balanced coding comparison on Qwen2.5 Coder 7B and restored the previous verified preset. Both arms scored 9/10 and Studio withheld a speed conclusion. All 237 local tests passed. These checks used an existing Windows 11 development PC. Clean-machine onboarding and physical budget hardware remain open.

### Windows release evidence · v0.16.0

**Validated for a narrow scope** in **Verify Windows release onboarding and clarify hardware coverage**. The local [v0.16.0 Windows ZIP](https://github.com/bryanbans/BenchLM/releases/tag/v0.16.0) matched both the release asset digest and [published checksum](https://github.com/bryanbans/BenchLM/releases/download/v0.16.0/windows-SHA256SUMS.txt). Authenticode reported both executables unsigned. The packaged CLI passed `sandbox-check`, including network and user-file isolation.

On a Windows 11 x64 Ryzen 7 7800X3D desktop with 64 GB RAM and RTX 5070 Ti, a fresh extraction and temporary data directory produced a live “OK” response from Qwen2.5 0.5B Q4_K_M with the b13265 CPU engine and zero offloaded layers. The test used the desktop app's local endpoints. It did not exercise browser download warnings, the wizard's individual controls or a clean OS. This desktop run qualifies no laptop or budget GPU. The smoke harness now closes the Windows launcher and its child. Repeat with the exact next release artifact.

From the source checkout, run `packaging/smoke_first_inference.py` with the extracted desktop executable path and `--desktop --backend cpu`. Separately run `benchlm-cli.exe sandbox-check` in the extracted folder.

**Source verification** · 222 tests discovered, 217 passed, two skipped and three previously reproduced source AppContainer issues. The packaged sandbox check is a separate result.

**Before promoting a new download**

- [x] Match the tag, release notes, checksum, Quick Start, preset labels and screenshots to the downloadable build. Test screening and restore from that package. Keep source-only features explicitly labeled until then.
- [ ] Repeat first launch from a browser download on clean Windows. Record publisher prompts, install prerequisites, wizard completion, first reply and offline restart. Publish signing status and checksum instructions with the release.
- [ ] Include a physical everyday PC result before making a performance claim for that class. Keep software budgets separate and invite [reviewed physical reports](guide/models.md#share-a-physical-pc-result) for uncovered devices.
- [ ] Check actual assets and preview limitations for every platform. Demonstrate one reproducible workflow on the released build and include failures alongside successes.

### Physical qualification matrix

Start with physical machines. The [8–12 GiB comparisons](benchmarks/8-12-gib.md) used software budgets on a larger card. Keep simulated budgets as regression fixtures in their own category. Every row below needs a recorded physical qualification run for this plan.

| Order | Target hardware | Primary test |
| --- | --- | --- |
| 1 | CPU-only laptop, 8 GB RAM | Small chat and coding models, download space, low-memory recovery |
| 2 | Integrated graphics, 16 GB RAM | Shared memory accounting, CPU versus GPU, battery and AC |
| 3 | GTX 1650, 4 GB | Conservative offload, desktop reserve, supported kernel fallback |
| 4 | RTX 3060 laptop, 6 GB | Sustained thermals and mixed placement |
| 5 | Radeon RX 6600, 8 GB | Windows Vulkan setup, attention and KV fallback without manual compilation |
| 6 | RTX 4060, 8 GB | Dense full fit and larger hybrid workloads |
| 7 | RTX 3060, 12 GB | MoE placement, prompt processing and context growth |
| 8 | Apple Silicon, 16 GB | Metal, unified memory pressure and recovery |
| 9 | Intel Arc and Linux AMD | Device selection, Vulkan heap detection and CPU fallback |

For 8–12 GB cards seek both 16 and 32 GB host RAM. Record memory generation, channel configuration and storage where known. Cover native Ubuntu CPU, CUDA and Vulkan in the [platform test plan](PLATFORM-VALIDATION.md). Identify substitutions and leave untested combinations open.

1. Test a clean packaged install and upgrade. Walk through hardware detection, task selection, download size and location, checksum, engine setup, first prompt, benchmark, optimization and handoff to chat. Repeat from Basic and Power using the replayable setup wizard.
2. Try a local GGUF offline. Interrupt a download, use a mismatched projector, simulate unavailable acceleration and run short of disk space. Verify actionable recovery, intact user files and no duplicate downloads.
3. Run the pinned 1.5B and 3B coding models and 3B vision model where feasible. Add a dense 7B and a larger MoE when safe. Document refusals and which smaller choice worked.
4. Repeat under normal desktop load and after warm-up. Measure resource growth, interaction delay, cancellation, thermal decline and restart. Set numeric responsiveness budgets from repeated stable runs before evaluating a change.
5. File a per-device record with exact build, OS, driver, runtime, tasks, settings, raw summary, failures, workaround and retest date. Classify each combination as verified, limited, unsupported or untested.

**Exit evidence** — The compatibility table links each verified row to a reproducible install-to-answer result. Preview badges remain until the relevant physical and packaging checks pass. A virtual machine or successful detection alone cannot qualify hardware.

## Stage 5. Long context

**Decision to enable** — How many pages or source files can this PC use effectively?

- [ ] Start at a passing short baseline. Test 8K, 16K, 32K, 64K and 128K only within model and resource limits. Count actual template, system, tool and input tokens. Reserve an explicit output allowance. Stop on memory pressure or preset time limits.
- [ ] Test retrieval at the beginning, middle and end, distractors, conflicting facts, missing evidence, page citations, multi-file edits and tool follow-ups. Vary locations and seeds. Check for silent truncation and stale prefix reuse.
- [ ] Compare cold ingestion, cached follow-up and growing conversations. Record loadable context, reliable recall, first visible answer, decode, memory, stability and task completion separately at every rung.
- [ ] Recommend the largest passing size within the user's latency and memory limits. Show model maximum, tested maximum and recommended size separately. Explain the first failed rung and suggest retrieval, a smaller prompt or another model.
- [ ] Integrate recommendations into setup, chat, documents and coding clients. Require confirmation before reducing context or discarding history.

**Exit evidence** — Demonstrate a case where a model loads more text than it can use reliably. Verify the recommendation on an unseen document and repository. Leave untested lengths unverified.

## Stage 6. Agent reliability

**Decision to enable** — Can this configuration finish a real job without repeated corrections?

- [ ] Build disposable offline repositories with known starting trees, expected diffs and executable tests. Include search, multi-file edits, build, failure diagnosis, correction and final verification. Keep fixtures deterministic and sandboxed.
- [ ] Cover valid JSON, schema adherence, choosing the correct tool or no tool, argument types, sequential calls, correlated IDs, result reuse, retry limits and recovery after invalid output or tool errors.
- [ ] Exercise OpenAI-compatible and Anthropic-compatible paths in streaming and non-streaming modes. Check partial arguments, reasoning boundaries, finish reasons, context exhaustion, cancellation, timeout and disconnected clients.
- [ ] Run packaged smoke tests with supported coding clients including Claude Code, Continue, Aider and Codex where available. Record client versions and distinguish adapter, model, template, sandbox and client failures.
- [ ] Compare one slot with two only when both contexts fit. Measure queue delay, fairness, isolation, memory and aggregate completed tasks. Return to one slot if responsiveness or correctness declines.

**Exit evidence** — Report first-attempt and eventual success, time to tested completion, retries and failure categories per model and API. Require ≥95% supported scenario success under stage 1 rules, zero unintended file changes and clean cancellation. Publish limitations per integration.

## Stage 7. Hardware intelligence

**Decision to enable** — Which model should I use for my task, and how much confidence should I have in that recommendation?

- [ ] Build separate rankings for conversation, programming, documents, reasoning, vision, offline research and agents. Filter by capabilities, memory, disk, context and privacy constraints before ranking verified quality, task time and sustained stability.
- [ ] Show **Measured on this PC**, **Measured on similar hardware** or **Estimated** beside each prediction. Include sample count, range, relevant hardware differences, engine version and age. Prefer fresh local evidence. Explain exclusions and offer a smaller fallback.
- [ ] Extend Hardware Lookup with filters for CPU, RAM, GPU, VRAM, OS, backend, model, quantization, context, task and build. Keep native chat, matched coding, custom GGUF, simulated budgets and physical runs separate. Show failures and incomplete submissions.
- [ ] Add a local-only hashed identity for imported models. Preserve pinned catalog comparisons. Verify new dense and MoE catalog entries against engine support, file digest, license, template, launch and task checks before promotion.
- [ ] Extend opt-in export with a field preview. Exclude private prompts, completions, paths, usernames, machine IDs, credentials and document contents. Allow saving without sending. Validate schema, units, hashes and plausibility, deduplicate contributions and flag outliers for review.
- [ ] Feed validated results into the wizard, Models, Optimize My PC and automatic routing. Explain each route, honor manual selection, invalidate stale records and allow users to clear history. Keep recommendations available offline.

**Exit evidence** — Test exact matches, near matches, conflicting evidence, unknown devices, stale results, malformed imports and an empty database. Compare predictions against held-out machines and publish error ranges by tier. A short probe alone cannot establish broad model superiority.

## Stage 8. Advanced inference

**Decision to enable** — Does an additional execution strategy deliver enough benefit to justify its cost?

1. Start from a reproducible stage 3 shortfall. Attribute time to weight reads, expert misses, synchronization, transfers, prompt processing, KV traffic or sampling. Separate cold startup cost from repeated generation.
2. Test one change at a time. Prioritize existing engine options and upstream improvements. Compare CPU/GPU overlap, adaptive retention of frequently used experts, bounded host buffers, attention kernels and KV placement. Preserve model routing decisions. Measure hit rate, transfer volume, host pressure and total task time.
3. Evaluate speculative decoding with a compatible draft or supported multi-token prediction. Measure acceptance, verifier overhead, additional memory, short-answer latency and long-answer throughput. Verify sampling behavior and task quality before enabling any default.
4. If the gap persists, prototype an optional backend behind the same lifecycle, cancellation, streaming, settings and result interfaces. Check platform support, provenance, license, pinned downloads, offline use, disk cost and rollback. Retain the managed standard GGUF path.
5. Test installation, automatic selection and fallback on each claimed device. Keep unsupported kernels and unverified approximations off by default. Present one setup and update experience across engines.

**Exit evidence** — Record a ship, revise or retire decision for each experiment. Require a repeatable gain on the target workload after setup costs, stage 1 quality and memory checks, and stage 6 compatibility where applicable. Retire experiments that merely shift cost into first response or degrade smaller models.

## Stage 9. Distributed computing

**Decision to enable** — Is a spare PC worth using for this model?

- [ ] Begin with an opt-in CLI experiment on a trusted isolated network. Keep normal operation loopback-only. Require explicit peer selection and protected transport before broader availability. Report which data leaves each machine.
- [ ] Record both hosts, available RAM and VRAM, engine compatibility, link throughput, round-trip delay, transfer volume and total power where measurable. Compare independent request routing with splitting one model across devices.
- [ ] Compare Qwen 2.5 Coder 32B Q4_K_M and Llama 3.3 70B Q4_K_M with Qwen3 30B-A3B as a control where supported. Use the best safe single-machine configuration on either host. Test load, prefill, first response, sustained decode and 4K/12K recall.
- [ ] Disconnect a peer, cancel a request, revoke access and restart. Verify cleanup, bounded retries and safe local recovery. Never silently send work to a new peer.

**Exit evidence** — For acceleration, require at least 8 tokens/s and 1.5× the best single-host decode, passing recall and acceptable end-to-end latency. If neither machine can run the model alone, report a capacity gain separately with absolute timings. Publish only sanitized results. Defer a Studio interface until the benefit and recovery behavior are demonstrated.

## Studio and release requirements

### One continuous setup and tuning experience

- Keep **Run setup again** available from both Basic and Power. Preserve current settings until confirmation. Show progress, time estimates where measured, cancellation, resume, errors and a clear next action. Support installed models and offline setup.
- Give first-time users a recommended choice and a reason. Let experienced users inspect and edit details without leaving the workflow. End with a working prompt and direct paths to chat, documents, coding clients and workflows.
- Use consistent names, units and evidence labels across the wizard, Models, benchmarking, optimization, history and lookup. Distinguish estimates from measurements. Include empty, partial, failed and restored states.
- Review real packaged screens at laptop sizes, high DPI and large text. Test keyboard navigation, focus return, accessible names, screen-reader announcements, contrast and status cues independent of color. Capture representative screens and verify the main interactions.

### Every iteration

1. Start from GitHub `main`. Identify the stage, user outcome and regression risk. Keep new Python work within the standard library and preserve the exact 17-package Windows audit in `packaging/package_windows_release.py`. Review any dependency change explicitly.
2. Use an isolated `BENCHLM_HOME`. Run focused checks and `python -m unittest discover -s tests -t . -v` for implementation changes. Test packaged sandbox behavior separately, record environment-dependent failures and investigate regressions without weakening isolation.
3. For performance changes, attach matched results and limitations. For UI changes, verify Basic and Power visually. For documentation, check links, examples and the staged diff.
4. Update this roadmap in the same commit. Keep the [README](../README.md), [user guide](README.md), [setup walkthrough](guide/start.md#setup-wizard) and [technical reference](GUIDE.md) aligned with shipped behavior. Lead major updates with benefits and a reproducible walkthrough.
5. Commit and push each verified iteration to `main`, confirm the remote revision and review relevant CI. Keep private measurements and identifying details out of public artifacts.

### Stable release decision

Use stages 1–7 to define and verify the supported scope for v1.0. Record exclusions explicitly. Experimental acceleration and distributed execution have independent ship decisions. Keep the following release work active alongside development.

- [ ] Confirm Windows package audit, signed installer, checksums, staged updater health check and rollback. Exercise failed updates and preservation of models, profiles and projects.
- [ ] Verify Windows source and packaged isolation, POSIX worker behavior, macOS signing and notarization, Ubuntu CI reliability and physical platform recovery before graduating previews.
- [ ] Run overnight multi-turn, streaming, cancellation under memory pressure and concurrent coding-client tests. Compare startup, memory, task success and speed against accepted baselines.
- [ ] Complete accessibility review, offline checks, release notes, screenshots, social preview, artifact verification and published download smoke tests. Record unresolved issues and the exact builds tested.

### Continuing product work

Keep the [longer-term designs](ROADMAP-REFERENCE.md#post-v10-vision-multi-model-harness-agents-voice--mobile-v1x) available for parallel development. Historical version numbers are planning estimates. Apply the same resource, privacy and correctness checks to each initiative.

| Workstream | Next decision | Evidence needed |
| --- | --- | --- |
| Documents and private workspaces | Improve OCR, encrypted portable backups and connector refresh | Rotated, low-resolution, handwritten and multilingual samples, verified restore and permission tests |
| Local tools and assistants | Add approved skills, side-by-side models, isolated worktrees and browser tasks | Explicit tool permissions, clean recovery, safe concurrent memory use and offline fallback |
| Project coordination | Evaluate project assistants and cooperating agents | Higher task completion within bounded time and memory, reviewable diffs and reliable cancellation |
| Mobile and voice | Explore paired devices, synchronization, local speech input and output | Revocable pairing, conflict recovery, privacy controls and measured idle cost |
| Maintenance | Normalize source line endings and review obsolete clone retention | No binary changes or unrelated churn, verified backups before any cleanup |

For prior implementation notes, benchmark history and packaging commands see the [v0.16.0 engineering reference](ROADMAP-REFERENCE.md). Use this roadmap for current priorities.
