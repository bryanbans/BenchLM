<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Turn your PC into a private AI powerhouse</h1>

<p align="center">
  Let BenchLM guide you through setup, then explore your files and build software on Windows.<br>
  You choose the model, what gets saved and when to work offline.<br>
  <strong>Free and open source. No account required.</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/latest"><img src="https://img.shields.io/github/v/release/bryanbans/BenchLM?label=release&color=2f81f7" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/inference-offline%20capable-2ea043" alt="Local inference available offline">
  <a href="#coding-tools"><img src="https://img.shields.io/badge/APIs-OpenAI%20%2B%20Anthropic-267973" alt="OpenAI and Anthropic compatible APIs"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bryanbans/BenchLM?color=8957e5" alt="MIT License"></a>
</p>

<p align="center">
  <strong><a href="https://github.com/bryanbans/BenchLM/releases/download/v0.27.0/BenchLM-0.27.0-windows-x64-setup.exe">Download for Windows x64</a></strong> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#why-benchlm">Why BenchLM</a> ·
  <a href="#model-fit">What can I run?</a> ·
  <a href="#smart-secure-safe">Privacy</a> ·
  <a href="#coding-tools">Integrations</a> ·
  <a href="docs/README.md">User Guide</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

<a id="see-it-in-action"></a>

<p align="center">
  <strong>No terminal required.</strong> Choose a task, review the suggested model and ask your first question.
</p>

![The Windows setup wizard checks the engine, recommends a coding model, tests it and opens Studio for a first conversation about Python lists.](docs/images/setup-240.gif)

<p align="center">
  <em>BenchLM v0.24.0 on Windows. This walkthrough uses an installed engine and model. On a new PC, the wizard guides you through the downloads.</em>
</p>

<a id="why-benchlm"></a>
<a id="what-benchlm-does"></a>
<a id="what-you-can-do"></a>
## Why BenchLM?

BenchLM is a private AI workspace for Windows. Start with what you want to do. The setup wizard checks your PC, recommends a model and shows the download size. You can go from setup to your first conversation without opening a terminal.

Start in **Basic** for everyday work. Switch to **Power** when you want to fine-tune model settings, review code changes or work with agents.

| Your goal | How BenchLM helps |
| --- | --- |
| [Choose a model](#model-fit) | See what fits your hardware before downloading. |
| [Research a question](#document-analysis) | Search across files and follow citations back to the source. |
| [Build software](#build-and-test) | Preview an app beside your conversation and test generated Python in isolation. |
| [Choose what gets saved](#smart-secure-safe) | Use Private Session to keep new messages out of saved chat history. |
| [Customize your setup](#benchmarks) | Try different settings with your own tasks and restore a verified preset. |

<a id="quick-start"></a>
<a id="guided-workflows"></a>
<a id="up-and-running-in-3-steps"></a>
## Get started on Windows

1. **[Download the Windows x64 installer](https://github.com/bryanbans/BenchLM/releases/download/v0.27.0/BenchLM-0.27.0-windows-x64-setup.exe)** and [verify the download](docs/guide/start.md#verify-the-windows-download). The installer is unsigned, so Windows may show an unknown publisher warning.
2. **Select Install and open.** BenchLM adds a Start menu shortcut for your account and opens Studio. Choose Everyday chat, Coding or Images and review the recommended downloads.
3. **Try your first question.** Choose **Save and open chat**. For chat or coding, you can start with an editable example. Nothing in your draft is sent until you choose Send.

**Already using BenchLM?** Close the app and CLI, then run the installer. Your models, chats and settings stay in place. Starting with v0.26.0, turn on **Automatic updates** in **Privacy & network** to get verified releases when you close the app. Setup tests the new desktop before switching. You can still open the previous version from Start. [Upgrade guide](docs/guide/start.md#upgrade-or-uninstall) · [Portable ZIP and checksums](https://github.com/bryanbans/BenchLM/releases/latest)

Initial downloads require internet access. Already have a model? [Open a compatible GGUF file](docs/GUIDE.md#open-your-own-gguf).

<a id="smart-secure-safe"></a>
## Choose what stays private

Once the engine and model are installed, you can disconnect from the internet and keep working. Open **Privacy & network** in Studio to choose how BenchLM handles connections and chat history.

- **Offline Lock** blocks remote connections from BenchLM. Other apps and external coding tools have their own network permissions.
- **Private Session** keeps new messages out of saved chat history. Earlier conversations and files stay where they are.
- **Windows AppContainer** isolates generated Python when you run it in Studio’s sandbox.

Saved local databases, including chats, memory and benchmark history, are unencrypted on disk. Protect access to your Windows account and storage.

[Review privacy, storage and security controls](docs/guide/privacy.md)

<a id="model-fit"></a>
## A model that fits your PC

Open **Models** and choose what you want to do. BenchLM checks available memory and suggests a model from its built-in catalog, even offline. You decide what to download.

Want more choices? Search public GGUF models on **Hugging Face**, compare file sizes and estimated memory fit, then choose a version. BenchLM checks the file against the publisher’s SHA-256 before adding it to your library. [How discovery works](docs/guide/models.md#discover-models).

A dedicated graphics card is optional. Many PCs can run a small model on the CPU. With more memory or a capable GPU, you can explore larger models and faster replies. BenchLM checks available memory and lets you review its recommendation before you commit to a download.

**Run a model larger than your graphics card’s memory.** For supported mixture-of-experts models, BenchLM shares the work between your GPU and CPU. See [how memory is allocated](docs/guide/models.md#large-models-across-gpu-and-system-memory) and what to expect on long prompts.

Choose from model families including Qwen, Llama, Gemma and DeepSeek. For image analysis, Studio helps you pair a vision model with its companion file.

[Explore model selection and hardware guidance](docs/guide/models.md)

<a id="model-routing"></a>
## Plan before you send

Start with a question, add a scanned page, then ask for a summary. Automatic routing can select an installed model for the next step while keeping the conversation together. Choose **Manual** to stay with your preferred model.

**Select Plan beside your draft** to preview the model and review the space needed for your prompt, conversation and relevant passages. Studio estimates image costs separately. Reserve room for the answer, adjust the numbers yourself or return to editing with **Back to draft**.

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

Ask what changed in a scanned notice, which expense exceeded its budget or where two policies disagree. Select a citation to open the original page and check the answer yourself. [How Studio links answers to pages](docs/guide/files.md#check-a-citation)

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

Connect Claude Code, Codex CLI, [OpenCode](examples/opencode/README.md) or a compatible editor to BenchLM’s local API. Follow requests, tool calls and resource use in Studio while you work.

BenchLM supports OpenAI-compatible Chat Completions and Responses, plus Anthropic-compatible Messages. External clients retain their own permissions and network settings.

In **Power** mode, open **Monitor & Logs** to see which local model handled a request. Expand the Codex CLI entry to check its status, timing and available memory.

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

*The walkthroughs use selected frames from BenchLM v0.23.1 and v0.24.0 on Windows with sample data and shortened waits. Answers vary by model and task.*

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
