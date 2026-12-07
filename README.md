<p align="center"><img src="benchlm/ui/logo.svg" width="76" height="76" alt="BenchLM Aperture logo"></p>

<h1 align="center">BenchLM</h1>

<p align="center"><strong>Turn your own work into the benchmark.</strong></p>

A leaderboard can't tell a print-shop owner which model will catch a missed pickup. **You decide what a good answer looks like.** Give two local models the same task, define the checks that matter, and see which one handles your work better.

<p align="center"><a href="https://github.com/bryanbans/BenchLM/releases/download/v0.3.0/BenchLM-0.3.0-windows-x64.zip"><strong>Download for Windows x64 ↓</strong></a> · <a href="examples/README.md">Explore the sample tasks</a> · <a href="docs/GUIDE.md">Read the guide</a></p>

## Try your first comparison

1. **Download.** Extract the Windows ZIP. [Release notes and checksums](https://github.com/bryanbans/BenchLM/releases/latest)
2. **Open.** Launch **BenchLM.exe**. Follow the setup guide to install the engine and a local model.
3. **Work.** In Basic mode, attach a file and ask a question you can check. For the [sample print shop](examples/README.md#1-small-business-owner--catch-a-missed-pickup-before-it-happens), ask how many press minutes remain and which order will miss pickup.
4. **Evaluate.** Switch to Advanced and choose **Make a benchmark**. Enter the answers you expect. With two models installed, run the saved task from **Hardware & benchmarks → Case library** and compare the results.

No account required. Once the engine and models are downloaded, you can run the comparison offline. Your files stay on your computer.

<img src="docs/images/desktop.png" alt="The print-shop job queue and shop rules attached to a question in BenchLM's Basic workspace" width="1280">

## What makes one model a better fit?

The shop has **30 minutes** of press time left. The gallery order needs **75 uninterrupted minutes**. A model can write a convincing schedule and still promise a pickup the shop can't make. Those two facts give you something concrete to check.

## Two models, one recorded comparison

Here is what a comparison looks like on BenchLM's built-in **Night Signals** coding suite. Both models tackled the same box-office bug, venue policy change, and festival scheduling problem.

[![Qwen 2.5 Coder 7B passed 1 of 3 tasks and 7 of 13 checks in 35.3 seconds, peaking at 6.73 GB. Qwen 3 30B-A3B passed 2 tasks and 12 checks in 74.2 seconds, peaking at 14.55 GB.](docs/images/model-comparison.png)](docs/images/model-comparison.png)

Both fixed the box-office bug. Only the 30B model passed every venue-policy check. On this machine, that extra success took about twice the time and GPU memory. If you only needed the ledger fix, the smaller model did the job.

*BenchLM 0.3.0, suite v2.0.0, Q4_K_M models, 8,192-token context, up to two attempts per task. Elapsed time includes setup. Peak memory is sampled across the whole GPU.* [Run the same suite](docs/GUIDE.md#multi-task-coding-benchmark-eval-coding-v2)

## Pick a task you know well

Each demo includes two fictional files, a ready-to-use prompt, and a checklist you can use to judge the answer yourself.

| For a… | Try this task | A detail worth checking |
| --- | --- | --- |
| Small business owner | [Plan today's print queue](examples/README.md#1-small-business-owner--catch-a-missed-pickup-before-it-happens) | Does the customer message offer Friday pickup as a proposal? |
| Student | [Practice for a lab quiz](examples/README.md#2-student--practice-the-reasoning-the-quiz-will-test) | Does the tutor notice that shade could explain the temperature difference? |
| Daily planner | [Turn scattered messages into a week plan](examples/README.md#3-personal-organization--make-a-week-plan-that-respects-closing-times) | Does the plan leave enough time to reach the parcel desk before it closes? |

## Share a case

Export a case from the Case library to share its fingerprint and redacted results. To let someone rerun a custom task, choose to include the prompt, checks, and source files. Imported results are labeled as unverified community reports. [Case export and import commands](docs/GUIDE.md#local-cases-and-source-inspection)

## Go further

[Choose a model](docs/GUIDE.md#models) · [Check your hardware](docs/GUIDE.md#hardware) · [Connect a coding tool](docs/GUIDE.md#connect-coding-tools) · [Run from source](docs/GUIDE.md#quick-start-from-source) · [Installation help](docs/GUIDE.md#install)

[Report an issue](https://github.com/bryanbans/BenchLM/issues/new) · [MIT License](LICENSE)
