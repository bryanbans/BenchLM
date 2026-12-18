<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Turn your PC into a private AI powerhouse</h1>

<p align="center">
  BenchLM recommends an AI model for your Windows PC and helps you set it up. <strong>No terminal required.</strong><br>
  Chat offline, check answers against your files, and build software with local AI.<br>
  <strong>Free, private and open source. No account or subscription required.</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/inference-offline%20capable-2ea043" alt="Local inference available offline">
  <a href="#coding-tools"><img src="https://img.shields.io/badge/APIs-OpenAI%20%2B%20Anthropic-267973" alt="OpenAI and Anthropic compatible APIs"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT License"></a>
</p>

<h3 align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64-setup.exe">Download for Windows x64</a> ·
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64.zip">Portable ZIP</a> ·
  <a href="docs/guide/start.md#verify-the-windows-download">Verify download (SHA-256)</a>
</h3>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#hardware">Will it run on my PC?</a> ·
  <a href="#smart-secure-safe">Privacy</a> ·
  <a href="docs/README.md">User Guide</a>
</p>

<h2 align="center">Who is BenchLM for?</h2>

<p align="center">
  Anyone getting started with local AI, people who work with private documents, and developers who want control over their models and tools.
</p>

<a id="see-it-in-action"></a>

<p align="center">
  <strong>From setup to your first answer</strong>
</p>

![The Windows setup wizard checks the engine, recommends a coding model, tests it and opens Studio for a first conversation about Python lists.](docs/images/setup-240.gif)

<p align="center">
  <em>This demo uses an installed engine and model. On a new PC, the wizard guides you through both downloads.</em>
</p>

<a id="why-benchlm"></a>
<a id="what-benchlm-does"></a>
<a id="what-you-can-do"></a>
## Why BenchLM?

**Local AI should be fast, private and predictable.** People who run models on their own PCs ask for the same things: the full quality of the model they chose, real speed on the GPU they already own, the files they already downloaded, and updates that never break a working setup. BenchLM is built around those needs, and it shows its measurements so you can check.

| What you want | How BenchLM delivers |
| --- | --- |
| [The model's full quality, with no hidden shortcuts](#full-quality) | Lossless by default: every expert and layer, a full-precision cache and unrestricted reasoning. Every setting in effect is listed and labelled by whether it can change answers. |
| [Large models on an 8–12 GB GPU](#model-fit) | Shares mixture-of-experts models between the GPU and CPU. Qwen3 30B-A3B generated 42–47 tok/s on 8 and 12 GiB budgets, and v0.36.0 processes long prompts up to 39% faster with identical answers. |
| [The models you already have](#your-own-models) | Opens any GGUF where it is, with no copying, converting, repacking or surprise downloads. |
| [Updates that keep a working setup](#safe-updates) | Verified updates, the previous version one click away, and a benchmark that shows whether an update made your setup slower. |
| [Proof, not promises](#benchmarks) | Measure speed alongside coding and tool-call pass rates on your own PC before you change a setting. |
| [See what your PC is doing](#monitor) | Watch prompt and generation speed, CPU, GPU, memory and temperature live, with warnings that tell you what to change. |
| [Find a model that fits](#hardware) | Get a recommendation for your task and free memory before downloading anything. |
| [Work privately](#smart-secure-safe) | Block BenchLM's remote connections with Offline Lock or start a Private Session to keep new messages out of chat history. |
| [Check an answer against your files](#document-analysis) | Search a folder of reports, open the cited passage and check the original PDF page. |
| [Build with your coding tools](#coding-tools) | Connect your editor or coding agent to a model on your PC, preview apps beside your chat and run Python in a Windows sandbox. |

<a id="hardware"></a>
## Will it run on my PC?

**Windows x64 is required. A dedicated GPU is optional.** Check **Task Manager → Performance → Memory → Available** with your usual apps open.

| Your PC | Where to start |
| --- | --- |
| Around 4 GiB of available RAM | Try Qwen2.5 Coder 1.5B for short chats or code on a CPU-only laptop. |
| 8 GiB or more available | Try a 3B or 7B model. Larger models may handle more complex tasks but respond more slowly on a CPU. |
| Dedicated graphics card | BenchLM checks free graphics memory and can share the work between your GPU and CPU. |

The CPU examples are planner estimates for a 4,096-token conversation window. Longer conversations and images can require more memory. [See what ran on a 16 GB graphics card](#model-fit).

AMD, Intel and integrated GPUs run on the optional Vulkan engine, installed in one click with no custom builds. **Check acceleration** confirms on your PC that every layer runs on the device. Radeon and Ryzen AI Max users can also [try experimental native HIP acceleration](docs/guide/models.md#try-native-amd-hip-on-windows). Discrete Radeon cards have not yet been tested on physical hardware.

<a id="quick-start"></a>
<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>
## Get started on Windows

1. **[Download the Windows x64 installer](https://github.com/bryanbans/BenchLM/releases/download/v0.36.0/BenchLM-0.36.0-windows-x64-setup.exe)** and [verify the download](docs/guide/start.md#verify-the-windows-download). The installer is unsigned, so Windows may show an unknown publisher warning.
2. **Select Install and open.** Choose chat, coding or images. Review the suggested model and download size.
3. **Select Save and open chat.** Type a question or edit the starter prompt, then choose **Send**.

The first downloads need internet access. Once the engine and model are installed, you can work offline. [Already have a GGUF model?](docs/GUIDE.md#open-your-own-gguf)

### Basic or Power?

| Start in Basic | Additional controls in Power |
| --- | --- |
| Get guided model recommendations | Adjust GPU and memory settings |
| Ask questions about files and write code | Review Git changes and work with external agents |
| Benchmark and tune your PC | Monitor live hardware, API requests and runtime logs |

Switch modes in the Studio header. Your models and conversations stay in place.

<a id="safe-updates"></a>
### Update without losing a working setup

Updates are your choice. In v0.26.0 or later, open **Privacy & network** to turn on verified updates, which install when you close BenchLM. Each download is checked against a signed checksum, and the new version is started in the background before it replaces yours. If it doesn't start, your current version stays in place.

- **The previous version stays one click away.** Open **BenchLM (previous version)** from the Start menu. It uses your existing models, chats and settings.
- **Check speed after an update.** After an update, **Benchmark My PC** offers to rerun your last test and shows the earlier and current results side by side, saying whether this version is slower, the same or faster. `benchlm-cli update-check` does the same from the command line.
- **Release notes state measured changes**, including the tests that were not run.

For older versions, [upgrade manually](docs/guide/start.md#upgrade-or-uninstall).

<a id="smart-secure-safe"></a>
## Choose what stays private

Studio runs downloaded models on your PC. Open **Privacy & network** to control what connects and what gets saved.

- **Offline Lock** blocks remote connections from BenchLM. Other apps and external coding tools have their own network permissions.
- **Private Session** starts a fresh chat with memory off. New messages stay out of saved history. Earlier chats and files you explicitly save remain on disk.
- **Windows AppContainer** isolates generated Python when you run it in Studio’s sandbox.

Saved local databases, including chats, memory and benchmark history, are unencrypted on disk. Protect access to your Windows account and storage.

[Review privacy, storage and security controls](docs/guide/privacy.md)

<a id="model-fit"></a>
## A model that fits your PC

<a id="your-own-models"></a>
**Already have models? Use them as they are.** **Open GGUF from disk** runs the file where it is, from any folder, with no copying, converting or repacking. A quick check of the file header catches incomplete downloads and missing parts before launch. BenchLM recognizes every tensor format its engine supports, including NVFP4, and lets the engine decide on formats newer than that instead of refusing the file.

**Your disk stays yours.** BenchLM downloads a model only when you choose one, and changing settings never downloads anything. Catalog downloads are pinned to the exact version BenchLM verified, so a later re-upload can't make them fail their checksum, and a damaged download is deleted with a clear message. Temporary files left by a forced close are removed the next time BenchLM starts, and uninstalling removes them too.

In **Models**, choose a task and select **Recommend**. Browse Qwen, Llama, Gemma and DeepSeek offline, or [search Hugging Face](docs/guide/models.md#discover-models) for more choices. Compare download sizes and estimated memory needs before you decide.

**Can you run a model larger than your GPU’s memory?** On a Windows PC with a 16 GB RTX 5070 Ti, BenchLM ran a 17.28 GiB Qwen3 30B-A3B model by sharing the work between the GPU and CPU. It answered short questions with both 16K and 32K context settings. Held to an 8 GiB GPU budget with its experts in RAM, the same model generated 42.4 tok/s, passed both tool-call checks and read a 12K-token prompt correctly. [See the measured results and tradeoffs](docs/ROADMAP-EVIDENCE.md#adaptive-expert-placement-in-v0270) · [8–12 GiB benchmarks](docs/benchmarks/8-12-gib.md)

**Long prompts are faster, with identical answers.** When part of a model stays in RAM, BenchLM loads it there up front instead of reading it from the file as needed. On the same PC, Qwen3 30B-A3B processed a 12K-token prompt 34% faster on an 8 GiB budget, 39% faster on 12 GiB and 20% faster on the full card, and gave identical answers at temperature 0. BenchLM also keeps 0.9 GiB of GPU memory free, because a full card lets Windows quietly move part of the model into shared memory, where prompts ran up to 20 times slower. [How it was measured](docs/ROADMAP-EVIDENCE.md#faster-prompts-and-safer-gpu-headroom-for-moe-in-v0360)

[Explore model selection and hardware guidance](docs/guide/models.md)

<a id="full-quality"></a>
## Full quality, with every setting shown

Faster isn't better if the answer changes. BenchLM's default **Quality (lossless)** profile runs the model file as published: full-precision FP16 cache, every expert and layer, and the sampling settings you or your app chose. Requests from your editor or agent reach the model as sent. BenchLM never skips experts, cuts reasoning short or quietly lowers precision to look faster. Thinking models reason until they finish unless you set a limit in **Model settings → Reasoning**, one setting for every model.

**Model settings** and `benchlm-cli status` list every engine setting in effect, from the exact command that is running. Each one is labelled:

| Label | Meaning | Examples |
| --- | --- | --- |
| Full quality | Changes speed or memory, not results | GPU and CPU placement, flash attention, batch size, how the model is loaded |
| Wording may vary | Same precision, but replies to identical prompts can differ slightly | Two requests at once, prompt-cache reuse |
| Reduced precision | Uses less memory and can change code and tool calls | Q8_0 or Q4_0 cache in **Balanced** or **Max Speed** |
| Can change answers | A limit you chose | Reasoning turned off or capped at a token budget |

Lower-precision profiles are always your choice, and **Compare profiles** measures their coding and tool-call pass rates on your PC before you switch. When a model fits in GPU memory and RAM, BenchLM never streams it from disk. On 8 and 12 GiB GPU budgets, BenchLM's placement ran a 7B coding model and a 30B mixture-of-experts model within 1% of llama.cpp's own placement, with the same file and engine build, and matched or beat it on coding and tool-call tests. That comparison predates v0.36.0's faster loading of experts in RAM. [See the matched benchmarks](docs/benchmarks/8-12-gib.md)

<a id="monitor"></a>
<a id="live-monitor"></a>
## See what your PC is doing

In **Power**, open **Monitor & Logs** to watch your hardware while a model works. Live readings cover CPU load, system memory, GPU load and memory, temperature and power. You can also see how much of the context window is in use, whether requests are waiting, and how fast each reply was processed and generated.

![Monitor & Logs shows live CPU, GPU memory, temperature, power, context and request readings with 10-minute history charts on an RTX 5070 Ti.](docs/images/monitor-300.png)

Warnings explain what to change, for example when GPU memory is nearly full or a model spills into slower shared memory. Readings your PC does not provide are marked unavailable, never estimated. On an RTX 5070 Ti, running the monitor had no measurable effect on generation speed.

[How the monitor works](docs/GUIDE.md#live-resource-monitor)

When your editor, a coding agent and a chat all send requests, BenchLM can answer two at once if the model fits on your GPU with its full context for each. On an RTX 5070 Ti with a 7B model, two replies took about as long as one. Other requests wait their turn fairly, one client at a time, and you can cancel any of them from **Requests in progress**.

[How parallel requests work](docs/GUIDE.md#parallel-requests)

Not sure your GPU is doing the work? **Check acceleration** loads a model on each GPU and the CPU, confirms every layer ran there and the answer is right, and measures the speed. A device that was never checked is labelled experimental. On one test PC an integrated Radeon ran every layer correctly but at a third of the CPU's speed, so BenchLM recommends the CPU for it.

[How the acceleration check works](docs/GUIDE.md#acceleration-check)

Looking for something newer? **Explore Hugging Face** on the Models page reviews a public repository and recommends one file: the best quality that fits on your GPU, or the closest to Q4_K_M when part of the model has to run from RAM. Large models published in several parts download as one, with every part checked. Each download keeps a record of its repository, revision, license and checksums, shown under the model.

[How model discovery works](docs/guide/models.md)

<a id="model-routing"></a>
## Plan before you send

Studio can switch installed models as you move from writing to reading a scan. Choose **Manual** to stay with your preferred model.

Select **Plan** to see how much room your draft, chat history, relevant passages and selected memory leave for the reply. Studio estimates image tokens separately. Adjust the budget or go **Back to draft**.

<p align="center">
  <img src="docs/images/studio-plan.png" width="458" alt="Studio counts one PDF passage in a 192-token prompt, reserves 1,024 tokens for the reply and shows 6,976 tokens free.">
</p>

[Explore the Studio planner](docs/GUIDE.md#plan-for-a-specific-request)

<a id="chat-with-your-documents-completely-offline"></a>
<a id="document-analysis"></a>
<a id="evidence-based-answers"></a>
<a id="living-knowledge-base"></a>
<a id="private-memory"></a>
<a id="automated-ai-workflows"></a>
## Follow an answer back to the source

Ask “Which expenses went over budget?” or “How did the cancellation policy change?” Select the filename and page in a citation to read the passage behind the answer. For a PDF, choose **View original PDF page** to check the figures in their original layout. [How citations work](docs/guide/files.md#check-a-citation)

![Studio answers a question about a meteor watch, then opens the cited page in the field guide.](docs/images/document-231.gif)

A **Private Space** groups documents Studio can search together. Link a folder to include files you update regularly. Use a **Working Brief** to collect your notes and pin useful answers in one place.

[Try a sample workspace](examples/README.md) · [Connect a local folder or MCP server](docs/GUIDE.md#use-an-mcp-connector)

<a id="build-and-test"></a>
<a id="projects"></a>
## Take an idea from conversation to working code

Describe a change and see the result beside your chat. With the [Nightshift camera planner](examples/nightshift/README.md), you can adjust exposure times, inspect the calculation and turn a timing bug into a repeatable test.

![The Nightshift preview updates from 50 complete frames at 10 seconds to 6 at 90 seconds as the exposure changes.](docs/images/nightshift-231.gif)

Run generated Python in a Windows AppContainer. For work across a repository, use [Projects](docs/PROJECTS.md) to inspect changes and review proposed actions.

<a id="claude-code-on-your-own-gpu"></a>
<a id="coding-tools"></a>
<a id="claude-code"></a>
<a id="codex-cli"></a>
## Bring local AI to your development tools

Open **Connect to BenchLM** in Basic or Power. Choose VS Code, Continue, Claude Code, Codex CLI, [OpenCode](examples/opencode/README.md), Open WebUI or a compatible app. Copy the local configuration, test the API, and check for a response from your client. Follow requests, tool calls and resource use in Studio while you work.

BenchLM supports OpenAI-compatible Chat Completions and Responses, plus Anthropic-compatible Messages. External clients retain their own permissions and network settings.

In **Power**, open **Monitor & Logs** to see each request's client, model, timing and speed alongside [live resource use](#monitor).

![Studio logs a Codex CLI request through the local Responses API and displays the model and request details.](docs/images/codex-231.gif)

[Connection guide](docs/GUIDE.md#connect-coding-tools) · [Projects guide](docs/PROJECTS.md)

<a id="benchmark-your-own-pc"></a>
<a id="compare-a-tuning-preset-with-your-baseline"></a>
<a id="track-performance-across-sessions"></a>
<a id="benchmarks"></a>
<a id="what-can-my-pc-run"></a>
<a id="models"></a>
<a id="coding-results"></a>
## Make the setup your own

Want more room for long conversations? Try **Context & Precision** in **Optimize My PC**. In Power mode, choose whether to use GPU acceleration and how much conversation the model can use at once.

Use **Benchmark My PC** to compare configurations. Turn a question about your documents or a coding challenge into a repeatable test, review the answers and restore a verified preset when you want to go back.

<details>
<summary>See the settings, Windows benchmarks and test hardware</summary>

![Optimize My PC compares three configurations of one local model on an RTX 5070 Ti.](docs/images/optimize-my-pc.png)

Both studies below used one Windows desktop with an RTX 5070 Ti. The 8 and 12 GiB limits in the coding study were software budgets. [Share a redacted result from your PC](docs/guide/models.md#share-a-physical-pc-result) to help expand coverage across laptops, AMD hardware and smaller GPUs.

[Compare settings on your PC](docs/guide/models.md#compare-placement-and-restore-a-preset) · [Explore 20 Windows test runs](docs/benchmarks/placement-023.md) · [Review coding benchmarks](docs/benchmarks/8-12-gib.md)

</details>

<a id="terminal-workspace"></a>
## For developers

The Windows download includes a standalone command-line interface. Use it to launch models, automate benchmarks or serve a local API. BenchLM is available under the [MIT license](LICENSE).

[User guide](docs/README.md) · [CLI and API reference](docs/GUIDE.md) · [Roadmap](docs/ROADMAP.md) · [Platform status](docs/PLATFORM-VALIDATION.md)

**Demo versions.** The setup GIF shows v0.24.0. The document, Nightshift and Codex GIFs show v0.23.1. The monitor screenshot shows v0.30.0. These Windows demos use sample data and shortened waits. Answers vary by model and task.

## Support BenchLM

BenchLM is free, open source (MIT), and independently built. Your support helps us test on more laptops and affordable GPUs.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000)](https://buymeacoffee.com/bryanbans)

**Sponsorships, hardware partnerships, and collaborations** · [Bryan Bans on GitHub](https://github.com/bryanbans) · [Bryan Bans on LinkedIn](https://www.linkedin.com/in/bryanbans/)

<p align="center">
  <strong>Private, capable AI on hardware you already own.</strong><br>
  ⭐ Star the repo if BenchLM is useful to you &nbsp;·&nbsp;
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Suggest a feature or report an issue</a> &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>
