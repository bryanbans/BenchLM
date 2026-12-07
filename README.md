<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">Some files make you pause at the upload button.</h1>

Every year, we get more AI tools. And every year, we upload a little more of our lives.

- The tax return you’re trying to make sense of
- The medical report you have questions about
- The job-cost report you only share with your team
- The notes you wrote for yourself

**BenchLM runs AI right where those files already are, on your PC.**

Talk through an idea, ask questions about a PDF, or get help debugging code. With a vision model, you can ask about photos and screenshots, too.

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip"><strong>Download BenchLM for Windows x64</strong></a><br>
  <sub>Free and open source (MIT) · No account or subscription</sub>
</p>

<p align="center">
  <a href="#what-you-can-do-with-benchlm">Use cases</a> ·
  <a href="#get-to-your-first-answer">Quick start</a> ·
  <a href="#models-and-hardware">Models &amp; hardware</a> ·
  <a href="#see-which-model-does-better-on-your-work">Model comparison</a> ·
  <a href="#connect-your-coding-tools">Coding tools</a> ·
  <a href="#help-and-documentation">Help</a>
</p>

## The Airplane Mode Test

The demo is BenchLM reading a PDF and answering a question with Airplane Mode on. Try it yourself once you’ve installed the engine and downloaded a model. Turn on Airplane Mode, unplug Ethernet if you use it, and ask about a detail you can check in the file.

<p align="center">
  <img src="docs/images/airplane-mode-demo.gif" alt="BenchLM analyzes an attached PDF in Airplane Mode" width="1080">
</p>

---

## What you can do with BenchLM

### Talk to the manual, then make the work better

When I worked in engineering, I spent a lot of time with dense manuals and procedures. I would’ve loved to talk to the manual. First I’d ask it to walk me through how a job was supposed to go. Then I’d ask the more interesting question. “Why are we doing this step twice?”

Picture a construction company owner with years of procedures for estimating, purchasing, and getting crews on site. He opens a few SOPs in BenchLM and asks it to review them together. Where do they disagree? Which instructions are vague enough for two supervisors to interpret differently? What are people copying from one form to the next? He can ask BenchLM to show him the passages, then draft clearer wording for the parts that are causing confusion.

“What would we change about the way we actually start a job?” Maybe estimating, purchasing, and the superintendent could all work from one job sheet. BenchLM can sketch that workflow, show who would own each handoff, and help him draft the SOP changes he’d bring to his team. He can even open a confidential job-cost report on the same PC and see how much crew time was logged waiting on materials. That gives him something specific to investigate before he changes how the team works.

[Try reviewing and improving a set of SOPs](examples/README.md#construction-improve-the-sops-and-the-work)

### A study partner who’s read what you’ve read

A law student has her own notes, PDF textbooks, and review sheets from her professors. She attaches the material she’s studying to one BenchLM chat on her PC and talks through it. “My notes say these cases come out the same way. What did I miss?” BenchLM can compare her notes with the textbook and the professor’s explanation and point her to the passage that clears it up.

When she has 45 minutes before dinner, she can ask what to reread and what to practice first. Then she can say, “Give me a new fact pattern and let me argue it before you tell me what I missed.” She’s got a study partner, a personal assistant, and a tutor, all in the same conversation.

[Try a study session with sample files](examples/README.md#law-school-practice-applying-a-rule)

### Make sense of the retirement paperwork on your desk

Say you’re retired and trying to make sense of an account statement, a health plan packet, and an estate planning draft. The statement gives you a gross amount. What will actually land in your bank account? Who can tell you whether your specialist visit needs approval? What’s that blank line in the attorney’s draft for? You can work through all three on your own PC and have BenchLM pull together the questions and page references you’ll want when you make those calls.

[Try the retirement workflow with sample files](examples/README.md#retirement-prepare-for-three-conversations)

---

## Get to your first answer

1. **Download and unzip the Windows x64 release.** [Download ZIP](https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip)
2. **Open `BenchLM.exe`.** The setup guide helps you install the engine and download a model.
3. **Attach a file with `+` and ask a question.** Try a PDF and ask about a detail you already know. Open the cited page to see where the answer came from. [Prompts and sample files](examples/README.md)

The ZIP includes the desktop app and `benchlm-cli.exe`. [Terminal setup](docs/GUIDE.md#windows-terminal) · [Release notes and checksums](https://github.com/bryanbans/BenchLM/releases/latest)

## Models and hardware

Open **Models** in BenchLM to see which downloads are likely to fit your computer. Pick one based on what you want to do first.

| What you want to do | Model to try | Weight download |
| --- | --- | ---: |
| Talk through documents or debug code | Qwen 2.5 Coder 7B | 4.36 GB |
| Ask about photos and screenshots | Qwen 2.5 VL 7B | 5.15 GB + vision projector |
| Work through a problem that takes more reasoning | DeepSeek-R1 Distill Qwen 14B | 8.37 GB |

Download size is disk space for the model weights. Check the app’s memory estimate too. The ready-to-download app is for **Windows x64**, with NVIDIA CUDA tested. The hardware guide covers AMD and Intel Vulkan options, Apple Silicon builds, and CPU mode. [Hardware guide](docs/GUIDE.md#hardware) · [Model guide](docs/GUIDE.md#models)

## See which model does better on your work

Say two models read the same job-cost report. One gets the standby cost right and the other mixes it up with the whole overrun. In **Advanced mode**, you can give both models the same question and files, compare their answers and speed, and save the expected figure as a check. Run it again when you try a different model. [Set up a repeatable check](docs/GUIDE.md#local-cases-and-source-inspection)

<details>
<summary><strong>See a side-by-side comparison</strong></summary>

<br>

[![Comparing two local models side by side in BenchLM](docs/images/model-comparison.png)](docs/images/model-comparison.png)

</details>

## Connect your coding tools

If your coding tool lets you set a custom endpoint, you can point it at BenchLM. Open **Advanced → Coding tools & API** for setup examples. BenchLM serves OpenAI-compatible chat completions and Anthropic-compatible messages on your PC’s loopback address. [Connect a tool](docs/GUIDE.md#connect-coding-tools)

---

## The Manifesto

I wanted to be able to open a sensitive file, think out loud about it, and ask all my follow-up questions without uploading it first. BenchLM is my way of making that possible on a PC. It’s free, it doesn’t ask for an account, and the code is here if you want to see how it works.

---

<a name="get-benchlm"></a>

## Help and documentation

- [Install or troubleshoot setup](docs/GUIDE.md#install)
- [Run BenchLM from source](docs/GUIDE.md#quick-start-from-source)
- [See how the benchmarks work](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2)
- [Report a problem or suggest a feature](https://github.com/bryanbans/BenchLM/issues/new)

---

<p align="center">
  If BenchLM helps you do something you used to put off, give the repo a star so other people can find it.<br>
  <a href="LICENSE">MIT License</a>
</p>
