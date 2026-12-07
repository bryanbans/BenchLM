<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-wordmark-light.svg">
    <img src="docs/images/logo-wordmark-light.svg" height="58" alt="BenchLM">
  </picture>
</p>

<h1 align="center">AI that lives on your PC.<br>Private, personal, powerful.</h1>

<p align="center">
  What if you could ask AI about a file you'd never upload?<br>
  <strong>With BenchLM, you can. The model runs on your PC, right where your files are.</strong>
</p>

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip"><strong>⬇ Download BenchLM (Windows x64)</strong></a> &nbsp;·&nbsp;
  <a href="#what-you-can-do-with-benchlm">Use cases</a> &nbsp;·&nbsp;
  <a href="#the-airplane-mode-test">The Airplane Mode Test</a> &nbsp;·&nbsp;
  <a href="#the-manifesto">Read the Manifesto</a>
</p>

<p align="center">
  <sub>Free and open source (MIT) · No account or subscription · Works with Wi-Fi off after setup</sub>
</p>

<br>

<p align="center">
  <img src="docs/images/airplane-mode-demo.gif" alt="BenchLM running in Airplane Mode with a private lab report PDF and zero internet connection" width="1080">
</p>

<p align="center">
  <sub><em>That’s a local model reading a PDF and answering a question with Airplane Mode on.</em></sub>
</p>

---

## What you can do with BenchLM

Pick a couple of files you’ve been meaning to sit down with and ask the question you actually care about. Here’s what that looks like.

### Find out why construction crews keep losing their first morning

A construction company owner has a purchasing procedure and a job-start procedure. Somehow, a crew still shows up before the materials do. He opens both procedures in BenchLM and follows the handoff from the purchase order to the crew schedule. He asks for a checklist to review with his superintendent, then pulls up a confidential job-cost report to see what the wait cost him.

> Compare my purchasing and job-start procedures. Who owns delivery confirmation? Show me where that responsibility is defined or where the handoff is unclear, then draft a checklist my superintendent could review.

[Try the construction workflow with sample files](examples/README.md#construction-fix-a-missed-delivery-handoff)

### Turn a semester of law school reading into exam practice

A law student can recite the rule, but applying it under exam pressure is a different skill. She opens her class notes and a few relevant casebook pages in BenchLM and asks it to quiz her on what changes when one fact changes. When she misses a distinction, she can open the cited passage and work through the court’s reasoning herself.

> Give me a new fact pattern that tests the distinction in these cases. Wait for my analysis. Then show me which fact I overlooked and point me to the relevant part of the reading.

[Try the law school workflow with sample files](examples/README.md#law-school-practice-applying-a-rule)

### Walk into retirement appointments with better questions

A retiree has an account statement, a health plan packet, and an estate planning draft spread across his desk. He wants to know what might actually land in his bank account, what his insurer needs to confirm before a specialist visit, and what to ask his attorney about a blank line in the draft. BenchLM helps him turn the stack into three short agendas, with the documents still on his own PC.

> Use these documents to make a short list of questions for my adviser, insurer, and estate attorney. Cite the document behind each question, show any relevant amounts or deadlines, and flag anything I need to confirm.

[Try the retirement workflow with sample files](examples/README.md#retirement-prepare-for-three-conversations)

---

## The Airplane Mode Test

Once the engine and model are installed, try this yourself. Turn on Airplane Mode and unplug Ethernet if it’s connected. Open BenchLM, attach a file, and ask about a detail you can check. You’ll get an answer while your PC is offline because your PC is doing the work.

---

## Get to your first answer

1. **Download and unzip** the [Windows x64 release](https://github.com/bryanbans/BenchLM/releases/latest).
2. **Open `BenchLM.exe`.** The setup guide helps you install the engine and choose a model that fits your PC.
3. **Attach a file with + and ask a question.** Basic mode has everything you need to get started. The [guided examples](examples/README.md) have prompts and sample files ready to go.

### See which model does better on your work

Here’s where BenchLM gets especially fun. In **Advanced mode**, give two local models the same question and the same files. You can compare their answers and speed, add a check for something you can verify in the source, and run the same task again when you try a new model.

<details>
<summary><strong>See a side-by-side comparison</strong></summary>

<br>

[![Comparing two local models side by side in BenchLM](docs/images/model-comparison.png)](docs/images/model-comparison.png)

*Try it with a question you already know the answer to. [Set up a repeatable check](docs/GUIDE.md#local-cases-and-source-inspection).*

</details>

---

## The Manifesto

The files you most want help with are often the ones you’re most careful about sharing. We built BenchLM so you could work through those files with AI on a computer you already own. You can start without an account, keep using it without a subscription, and read or change the code under the MIT license. And whenever you want to see what local really means, you can pull the plug and keep asking questions.

---

## Get BenchLM

**[Download BenchLM for Windows x64](https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip)** · [Release notes & checksums](https://github.com/bryanbans/BenchLM/releases/latest) · [Guided examples](examples/README.md) · [User Guide](docs/GUIDE.md)

<details>
<summary><strong>Want to look under the hood?</strong></summary>

- [Connect a local coding tool](docs/GUIDE.md#connect-coding-tools)
- [Hardware & GPU support](docs/GUIDE.md#hardware)
- [Choosing local models](docs/GUIDE.md#models)
- [Run BenchLM from source](docs/GUIDE.md#quick-start-from-source)
- [Installation help](docs/GUIDE.md#install)

</details>

---

<p align="center">
  If BenchLM helps you do something you used to put off, give the repo a star so other people can find it.<br>
  <a href="https://github.com/bryanbans/BenchLM/issues/new">Tell us what could work better</a> · <a href="LICENSE">MIT License</a>
</p>
