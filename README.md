<p align="center"><img src="benchlm/ui/logo.svg" width="76" height="76" alt="BenchLM Aperture logo"></p>

<h1 align="center">BenchLM</h1>

<p align="center"><strong>Your AI. Your Files. Your Hardware.</strong></p>

<p align="center"><strong>BenchLM is a private AI assistant that runs on your own computer.</strong><br>
Ask questions about a document, turn scattered notes into a plan, or draft a reply. Your files stay with you.</p>

<p align="center">Curious which model handles your work best? Give two models the same task and compare their answers side by side.</p>

<p align="center"><a href="https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip"><strong>Download for Windows x64 ↓</strong></a> · <a href="#meet-your-personal-ai">Try a sample task</a> · <a href="docs/GUIDE.md">Read the guide</a></p>

## Get started

1. **Download.** Extract the Windows x64 ZIP. [Latest release and checksums](https://github.com/bryanbans/BenchLM/releases/latest)
2. **Open.** Launch **BenchLM.exe**. The setup guide helps you install the engine and choose your first model.
3. **Work.** Attach a file or ask a question in Basic mode. Try “Which decisions did we make in these notes, and who agreed to each next step?”
4. **Improve.** When you're ready, install a second model and compare how both handle that question in Advanced mode.

**No account or subscription required.** Once the engine and model are downloaded, you can work offline.

## Meet your personal AI

Start in **Basic** with a question and the files you'd ordinarily open to answer it. Try one of these with the sample files and prompt provided.

<img src="docs/images/desktop.png" alt="BenchLM in Basic mode with a print-shop job queue and shop rules attached to a question about today's schedule" width="1280">

| If you're trying to… | Ask BenchLM |
| --- | --- |
| [Run a small print shop](examples/README.md#1-small-business-owner--catch-a-missed-pickup-before-it-happens) | “Which jobs fit on the press today? Flag the pickup we'll miss and draft a message to the customer.” |
| [Study for a lab quiz](examples/README.md#2-student--practice-the-reasoning-the-quiz-will-test) | “Quiz me on my field notes one question at a time. If I say the plants caused the temperature drop, ask me what else could explain it.” |
| [Organize a busy week](examples/README.md#3-personal-organization--make-a-week-plan-that-respects-closing-times) | “Find a time when I'm free and the parcel desk is open. Tell me what to bring.” |

## Why local AI?

A customer queue, an unpublished paper, and a personal calendar can all be useful context for an assistant. BenchLM lets you ask about them without uploading them to a cloud service. You choose the model, your hardware runs it, and you decide what to share.

## Turn your own work into the benchmark

Would you trust your assistant to promise a customer a pickup time? In the print-shop example, the press has **30 minutes free** and the gallery order needs **75 uninterrupted minutes**. A useful answer should catch the conflict before you send that email.

**You decide what a good answer looks like.** In Advanced mode, choose **Make a benchmark** and enter the values you expect, such as the minutes remaining and the order at risk. Open **Hardware & benchmarks → Case library** and run the saved task with two installed models. Read their answers, see which checks passed, and compare elapsed time and peak GPU memory.

## Compare models side by side

On the built-in Night Signals coding suite, both models fixed the box-office bug. Only the larger model passed every venue-policy check. If the ledger fix was all you needed, the smaller model delivered it while using less memory.

[![On an RTX 5070 Ti, Qwen 2.5 Coder 7B passed 7 of 13 checks in 35.3 seconds using 6.73 GB peak GPU memory. Qwen 3 30B-A3B passed 12 in 74.2 seconds using 14.55 GB.](docs/images/model-comparison.png)](docs/images/model-comparison.png)

<details>
<summary>Run this comparison or share your own case</summary>

One run per model on Windows 11 with BenchLM 0.3.0, suite v2.0.0, Q4_K_M models, an 8,192-token context, and up to two attempts per task. Elapsed time includes setup. Peak memory is sampled across the whole GPU. [Run the same suite](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2)

Export a case to share its fingerprint and redacted results. You choose whether to include the prompt, checks, and source files for someone else to rerun. [Share a case](docs/GUIDE.md#local-cases-and-source-inspection)

</details>

## Build your private workspace

Start with one file you know well. Ask which passage in a research paper supports a claim, or turn project notes into owners and deadlines. Save a question you care about and you'll have a first test for the next model you try.

**[Download BenchLM for Windows](https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip)** · [Try the guided examples](examples/README.md)

**For power users** · [Connect a coding tool](docs/GUIDE.md#connect-coding-tools) · [Explore hardware support](docs/GUIDE.md#hardware) · [Choose a model](docs/GUIDE.md#models) · [Run from source](docs/GUIDE.md#quick-start-from-source)

[Installation help](docs/GUIDE.md#install) · [Report an issue](https://github.com/bryanbans/BenchLM/issues/new) · [MIT License](LICENSE)
