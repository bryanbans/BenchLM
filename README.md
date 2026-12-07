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

Talk through an idea, ask a PDF a question, or get help debugging code. With a vision model, you can ask about photos and screenshots, too.

<p align="center">
  <a href="https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip"><strong>⬇ Download BenchLM (Windows x64)</strong></a> &nbsp;·&nbsp;
  <a href="#what-you-can-do-with-benchlm">Use cases</a> &nbsp;·&nbsp;
  <a href="#the-airplane-mode-test">The Airplane Mode Test</a> &nbsp;·&nbsp;
  <a href="#the-manifesto">Why BenchLM exists</a>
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

## The Airplane Mode Test

Once you’ve installed the engine and downloaded a model, switch on Airplane Mode. Unplug Ethernet if you’re using it. Open a file in BenchLM and ask it a question. That answer coming back with the internet off? Your PC did that.

---

## Get to your first answer

1. **Download and unzip** the [Windows x64 release](https://github.com/bryanbans/BenchLM/releases/latest).
2. **Open `BenchLM.exe`.** The setup guide helps you install the engine and choose a model that fits your PC.
3. **Attach a file with + and ask a question.** Basic mode has everything you need to get started. The [guided examples](examples/README.md) have prompts and sample files ready to go.

### See which model does better on your work

If two models give you different answers about the same document, which one would you use again? In **Advanced mode**, give them the same question and files, compare their answers and speed, and check a detail yourself. Save the check and you can run it again the next time you try a model.

<details>
<summary><strong>See a side-by-side comparison</strong></summary>

<br>

[![Comparing two local models side by side in BenchLM](docs/images/model-comparison.png)](docs/images/model-comparison.png)

*Try it with a question you already know the answer to. [Set up a repeatable check](docs/GUIDE.md#local-cases-and-source-inspection).*

</details>

---

## The Manifesto

I wanted to be able to open a sensitive file, think out loud about it, and ask all my follow-up questions without uploading it first. BenchLM is my way of making that possible on a PC. It’s free, it doesn’t ask for an account, and the code is here if you want to see how it works.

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
