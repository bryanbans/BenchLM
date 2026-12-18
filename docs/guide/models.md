[BenchLM](../../README.md) / [User guide](../README.md) / **Models**

# Choose a model and measure performance

[Start](start.md) · [Files](files.md) · **Models** · [Projects](code.md) · [Tools](tools.md) · [Privacy](privacy.md) · [Help](help.md)

**Automatic** is the default for local Studio Chat. With one model installed, you can start working immediately. With several, BenchLM can switch models as the task changes. It only chooses installed models.

## Try native AMD HIP on Windows

AMD Radeon and Ryzen AI Max users can try the experimental HIP engine on Windows x64. Check [AMD's Windows compatibility matrix](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityryz/windows/windows_compatibility.html) and install the matching AMD driver and ROCm 10 runtime using [AMD's llama.cpp guide](https://rocm.docs.amd.com/projects/ai-ecosystem/en/latest/inference/llamacpp.html).

1. Stop any model running in Studio. With Offline Lock off, open **Setup wizard → Check engine**. If an engine is installed, choose **Change engine**.
2. Select **AMD HIP / ROCm · Experimental**, check the download size, then install. BenchLM verifies the pinned llama.cpp archive and checks that exactly one ROCm GPU reports usable memory before activation. A failed probe keeps the existing engine.
3. Choose a small text model, test a reply, then try a larger model only if the memory estimate fits. On a Ryzen AI Max integrated GPU, the planner budgets shared RAM once using the reported GPU memory and available system RAM.
4. Inspect the model's launch information and GPU offload in **Monitor & Logs**. Enable Offline Lock after installing the engine and models. If HIP fails, return to setup and choose Vulkan or CPU only.

Alternatively, with Studio closed, use `benchlm setup --backend rocm --dry-run` and `benchlm setup --backend rocm` (use `benchlm-cli.exe` from the Windows portable folder). The HIP path is experimental. Physical AMD inference, multi-GPU, full-window accuracy and speed claims remain unqualified. No driver or system settings are changed by BenchLM.

## Benchmark and tune your PC

1. Open **Setup wizard** in the sidebar. For CPU-only laptops and shared graphics, start with Qwen 2.5 Coder 1.5B for chat or code. Try 3B if memory allows. For images, Qwen 2.5 VL 3B also needs a projector. Use a verified text model for the baseline test.
2. Choose **Save and benchmark**, or open **Benchmark My PC** in Basic or Power. Select the model, choose **Quick** and press **Run baseline**. This unloads the active model. Check the speed, delay before the first token, system memory use and both short answers.
3. Open **Optimize My PC**. Choose **Everyday chat** or **Coding** and press **Run comparison**. Each trial changes settings such as CPU threads, context size and cache precision. Only trials passing both checks can win a preset. More context leaves room for longer inputs but uses memory.
4. Select **Fastest**, **Balanced** or **Context & Precision**, then **Compare with baseline**. Retest the preset using the same test length. The baseline retest uses chat. The five-pair comparison below follows the saved task. A fast model can still miss an answer.
5. Start a passing preset from **Optimize My PC**. Use [a task benchmark](#compare-models-on-a-task) for a document or coding problem that matters to you.

BenchLM uses **Context & Precision** to describe a preference for context length and cache precision. The short checks cannot establish overall quality.

![Studio presents measured settings and the trials used to select a preset.](../images/optimize-my-pc.png)

### Compare placement and restore a preset

To check a saved recommendation, open **Optimize My PC**, choose the preset and select **Compare with baseline**. In **Quick screening**, choose the five-pair llama.cpp comparison directly. It supplies its own native reference. Coding uses ten new Python questions. Return to the preset to see how many checks each side passed when the latest screen matches those settings. A miss blocks a speed conclusion. Starting the preset remains your choice.

With **Quick screening** selected and no preset attached, choose **Compare stock and BenchLM**. Allow time for ten launches. The order varies in each pair. The results show the median and range for five warm replies per side, plus ten distinct exact-answer checks per side. Open **Review all ten checks** to see whether a reply missed the answer, added text or hit the token limit. The time for correct answers excludes misses. Compare the pass lists before comparing times. Earlier screens repeated two questions and are labeled separately.

Studio shows the lowest available system RAM it sampled. If it falls below 1.5 GiB, close heavy apps or choose a smaller model. A timing interval requires six or more comparable Studio sessions and passing checks. Repeating a run without restarting counts toward the same session.

Open **Launch settings and raw timings** for the command settings and individual measurements. A lower time with a missed check is a reason to investigate. This screen never applies a winner.

Start a passing catalog text preset in **Optimize My PC**. After the model starts, BenchLM checks the launch against the measured settings. Open **Benchmark history → Verified launches** to restart the latest or restore the previous distinct preset, even after reopening Studio. Check the model, task, precision and GPU reserve before switching. Private sessions do not add entries. Older runs without launch evidence retain the original compatibility checks.

## Sustained tests and history

Choose **Sustained** for one or five minutes to measure repeated replies. Compare speed, first-token time and system memory in the early, middle and late windows. Keep power mode and background apps consistent. The final reply and repeated accuracy checks can finish after the timer. If results look worse, repeat under the same conditions before changing settings.

Open **Benchmark history** to compare saved runs of the same length. Select a bar to change the reference when at least three matching runs are available. **Start selected settings** requires passing checks and a compatible engine, model, hardware and placement. If a file changed, run a new benchmark.

Studio retains up to 100 completed summaries in a local, unencrypted database. Private Session skips history. [Review the measurements, time windows and export rules](../../README.md#benchmark-your-own-pc).

## Share a physical PC result

A report from a CPU-only laptop, integrated GPU or 4–8 GB card helps others judge what fits. On the actual device, install a catalog text model that fits. Open **Benchmark My PC**, choose **Quick**, run the baseline and review the JSON under **Save or share results**. For the Windows ZIP, you can also open PowerShell in the extracted folder and run this example with the listed model installed.

```powershell
.\benchlm-cli.exe bench-hardware qwen2.5-coder-1.5b --export result.json
```

Review the file yourself. A [hardware report](https://github.com/bryanbans/BenchLM/issues/new?template=hardware-benchmark.yml) is optional and public. Include the actual hardware, OS, runtime, power mode and any limits you imposed. Use a standalone Quick baseline. Leave out private paths, usernames, logs and screenshots containing personal details. If setup failed before a report was created, describe the failing step and error with identifying information removed.

## Choose a priority

Use **Model** beside the message box in Basic or Power. Studio remembers the setting in this browser.

| Mode | When to use it | What affects the choice |
| --- | --- | --- |
| **Automatic** | You alternate between short questions, code and files. | The request, attachments, local coding results and available memory. |
| **Fastest** | You want rapid drafts. | GPU fit comes first, then measured generation speed or an estimate. Loading time is separate. |
| **Highest Quality** | You can wait for a more capable model. | Coding results, available context, model capacity and cache precision. These signals cannot guarantee accuracy. |
| **Manual** | You need repeatable comparisons. | Choose a model in the header. Custom tuning also switches you to Manual. |

## Watch a routing decision

1. Ask a short question in Automatic. Look beneath the answer for the model name.
2. Follow up with *“Write a Python function that counts complete exposures in a fixed time budget. Test the exact boundary.”*
3. Expand the model explanation above the message box. Check the task, available GPU memory, placement and context window. Compare the model names under both replies.

On our test PC, the router moved from a 7B model to a 30B model for code. The larger model passed two local coding checks out of three. The smaller one passed one. [See measured results](../benchmarks/8-12-gib.md). Staying on the same model can be correct if it still fits best.

**Why can a long chat slow down?** The model and the text it needs to remember share memory. BenchLM can adjust cache precision or split work between GPU and CPU. A fresh chat with just the relevant excerpts can leave more room. Studio loads one model at a time, so switching can delay the first word.

## Compare models on a task

Open **Guides → Run a benchmark**. Choose a case and one or two compatible installed models. Compare checks passed first, then elapsed time and peak GPU memory when available. A fast invoice answer is useful only if it extracts the right amounts.

![A guided comparison shows correctness, elapsed time and memory for two models.](../images/guided-benchmark-demo.gif)

To repeat a real failure, switch to **Power** and choose **Make a benchmark** in Chat. Enter the values a document answer must contain or assertions a Python solution must pass. BenchLM keeps the expected answers out of the prompt. [Try the camera timing case](../../examples/nightshift/README.md#benchmark-a-fix).

## Give routing better evidence

For **Fastest**, measure model speed in **Power → Hardware & benchmarks → Measure Selected Model Speed**. Repeat for each candidate. For coding, choose **Run Coding Benchmark** on the same screen or use the [local coding suite](../GUIDE.md#model-routing) with working Python isolation. A document benchmark helps you compare answers yourself. It does not establish coding ability.

[Open your own GGUF](../GUIDE.md#open-your-own-gguf) · [Inspect hardware fit](../GUIDE.md#hardware)

---

[← Files](files.md) · [All topics](../README.md) · [Next → Build an app and review code](code.md)

## Discover models

In **Models**, choose a task and select **Recommend**. Try **Use less memory** on a busy PC. Recommendations use the built-in catalog and work with Offline Lock enabled. Review the suggestion before choosing a download or changing the running model.

For more options, open the Hugging Face search and enter a public model name. Online search sends your query to Hugging Face. Reviewing a repository requests its file metadata. BenchLM compares sizes locally against free disk space, available RAM and dedicated GPU memory after reserves. Shared GPU memory counts only once. The suggested file favors GPU fit and Q4_K_M. Actual capacity depends on context, cache and runtime overhead. Check the Studio planner after download.

Review the publisher and license before downloading. Only selected single-file text GGUFs with size and SHA-256 metadata are listed. Gated models, adapters, split files and image projectors are excluded. BenchLM pins the repository revision, checks the SHA-256 and reads the GGUF architecture before adding a file. These checks establish consistency with the publisher’s metadata. Choose publishers you trust. Use the built-in vision catalog for images.

## Large models across GPU and system memory

A mixture-of-experts (MoE) model routes each token through a subset of its weights. BenchLM reads the installed GGUF to measure expert blocks. When the full model exceeds GPU memory, it can keep attention on the GPU and assign some expert blocks to the CPU. The plan shows the estimated split. Free memory can change between preview and launch.

On a single dedicated CUDA GPU, the planner considers a smaller prompt processing batch when you set a GPU reserve, usable RAM is smaller than the model, or a memory retry is in progress. It uses the smaller batch only if another complete expert block fits on the GPU. The context and cache precision stay the same. Long prompts may take longer to process. The planner requires tensor and attention metadata for this choice.

A GPU reserve also skips the automatic speed comparison, including previously saved results. This keeps a faster launch from silently replacing the memory plan. The reserve is a planning target. Other applications and runtime overhead affect actual free memory.

On a qualifying hybrid CUDA startup failure due to GPU memory, BenchLM tries a GPU budget 1 GiB below the failed estimate before moving all routed experts to RAM. This temporary limit does not change the saved GPU reserve. An explicit CPU-only launch remains on the CPU. See the [Windows measurements](../ROADMAP-EVIDENCE.md#adaptive-expert-placement-in-v0270).

### Quick inference check

Run `benchlm-cli.exe bench qwen3-30b-a3b --json` from the installed version folder with that model and the local runtime available. Substitute your installed model ID as needed. The command waits for startup, then measures two short coding turns. It requests non-thinking mode, temperature zero and up to 1,024 generated tokens per turn. An error, incomplete reply or missing token count stops the benchmark. The reported rate includes prompt processing time. These timings do not grade the generated code.
