<p align="center"><img src="benchlm/ui/logo.svg" width="76" height="76" alt="BenchLM Aperture logo"></p>

<h1 align="center">Your AI. Your files. Your hardware.</h1>

<p align="center"><strong>BenchLM is a private AI assistant that runs on your own computer.</strong><br>
Ask questions about a document, turn scattered notes into a plan, or draft a reply. Your files stay with you.</p>

<p align="center">Curious which model handles your work best? Give two models the same task and compare their answers side by side.</p>

<p align="center"><a href="https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip"><strong>Download for Windows x64 ↓</strong></a> · <a href="#meet-your-personal-ai">Try a sample task</a> · <a href="docs/GUIDE.md">Read the guide</a></p>

<img src="docs/images/desktop.png" alt="BenchLM in Basic mode with a print-shop job queue and shop rules attached to a question about today's schedule" width="1280">

## Meet your personal AI

Start in **Basic** with a question and the files you'd ordinarily open to answer it. Try one of these with the sample files and prompt provided.

| If you're trying to… | Ask BenchLM |
| --- | --- |
| [Run a small print shop](examples/README.md#1-small-business-owner--catch-a-missed-pickup-before-it-happens) | “Which jobs fit on the press today? Flag the pickup we'll miss and draft a message to the customer.” |
| [Study for a lab quiz](examples/README.md#2-student--practice-the-reasoning-the-quiz-will-test) | “Quiz me on my field notes one question at a time. If I say the plants caused the temperature drop, ask me what else could explain it.” |
| [Organize a busy week](examples/README.md#3-personal-organization--make-a-week-plan-that-respects-closing-times) | “Find a time when I'm free and the parcel desk is open. Tell me what to bring.” |

## Why local AI?

You can open a private document and ask about it without uploading it to a cloud service. You choose the model, and your computer runs it. Once you've downloaded the engine and a model, you can keep working offline. No account or subscription is required.

## Get started

1. **Download.** Get the Windows x64 ZIP above and extract it. [Release notes and checksums](https://github.com/bryanbans/BenchLM/releases/latest)
2. **Open.** Launch **BenchLM.exe**. The setup guide walks you through installing the engine and choosing your first model.
3. **Work.** Attach a file in Basic mode, ask a question, and review the answer alongside your source.
4. **Evaluate when you're ready.** Install a second model and try the same task with both.

## Turn your own work into the benchmark

Would you trust your assistant to promise a customer a pickup time? In the print-shop example, the press has **30 minutes free** and the gallery order needs **75 uninterrupted minutes**. A useful answer should catch the conflict before you send that email.

**You decide what a good answer looks like.** In Advanced mode, choose **Make a benchmark** and enter the values you expect, such as the minutes remaining and the order at risk. Open **Hardware & benchmarks → Case library** and run the saved task with two installed models. Read their answers, see which checks passed, and compare elapsed time and peak GPU memory.

### Two models, one recorded comparison

On the built-in Night Signals coding suite, both models fixed the box-office bug. Only the larger model passed every venue-policy check. If the ledger fix was all you needed, the smaller model delivered it while using less memory.

[![On an RTX 5070 Ti, Qwen 2.5 Coder 7B passed 7 of 13 checks in 35.3 seconds using 6.73 GB peak GPU memory. Qwen 3 30B-A3B passed 12 in 74.2 seconds using 14.55 GB.](docs/images/model-comparison.png)](docs/images/model-comparison.png)

<details>
<summary>Run this comparison or share your own case</summary>

One run per model on Windows 11 with BenchLM 0.3.0, suite v2.0.0, Q4_K_M models, an 8,192-token context, and up to two attempts per task. Elapsed time includes setup. Peak memory is sampled across the whole GPU. [Run the same suite](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2)

Export a case to share its fingerprint and redacted results. You choose whether to include the prompt, checks, and source files for someone else to rerun. [Share a case](docs/GUIDE.md#local-cases-and-source-inspection)

</details>

## Our philosophy

You should be able to ask for help with the files on your desk and decide where those files go. You should also be able to tell when an answer deserves your trust. BenchLM puts both decisions in your hands.

**For power users** · [Connect a coding tool](docs/GUIDE.md#connect-coding-tools) · [Explore hardware support](docs/GUIDE.md#hardware) · [Choose a model](docs/GUIDE.md#models) · [Run from source](docs/GUIDE.md#quick-start-from-source)

[Installation help](docs/GUIDE.md#install) · [Report an issue](https://github.com/bryanbans/BenchLM/issues/new) · [MIT License](LICENSE)
