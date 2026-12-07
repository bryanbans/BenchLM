<p align="center"><img src="benchlm/ui/logo.svg" width="76" height="76" alt="BenchLM Aperture logo"></p>

<h1 align="center">BenchLM</h1>

<p align="center"><strong>Turn your own work into the benchmark.</strong></p>

A leaderboard can't tell a print-shop owner which model will catch a missed pickup. Give two local models the same job queue, tell BenchLM what a correct answer should include, and see how each one does on your computer.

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

| Compare side by side | What to look for |
| --- | --- |
| **Answers and checks passed** | Did each model flag the gallery order and report 30 minutes remaining? Read both answers, then inspect which expected values matched. |
| **Elapsed time** | How long did each model take to finish the same task? |
| **Peak GPU memory** | How much memory was in use across the GPU during each run? BenchLM samples this when available, including memory used by other apps. |

If only one model catches the missed pickup, you have a reason to use it for scheduling. If both pass, speed and memory can help you choose between them.

## Pick a task you know well

Each demo includes two fictional files, a ready-to-use prompt, and a checklist you can use to judge the answer yourself.

| For a… | Try this task | A detail worth checking |
| --- | --- | --- |
| Small business owner | [Plan today's print queue](examples/README.md#1-small-business-owner--catch-a-missed-pickup-before-it-happens) | Does the customer message offer Friday pickup as a proposal? |
| Student | [Practice for a lab quiz](examples/README.md#2-student--practice-the-reasoning-the-quiz-will-test) | Does the tutor notice that shade could explain the temperature difference? |
| Daily planner | [Turn scattered messages into a week plan](examples/README.md#3-personal-organization--make-a-week-plan-that-respects-closing-times) | Does the plan leave enough time to reach the parcel desk before it closes? |

## Go further

[Choose a model](docs/GUIDE.md#models) · [Check your hardware](docs/GUIDE.md#hardware) · [Connect a coding tool](docs/GUIDE.md#connect-coding-tools) · [Run from source](docs/GUIDE.md#quick-start-from-source) · [Installation help](docs/GUIDE.md#install)

[Report an issue](https://github.com/bryanbans/BenchLM/issues/new) · [MIT License](LICENSE)
