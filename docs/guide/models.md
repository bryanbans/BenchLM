[BenchLM](../../README.md) / [User guide](../README.md) / **Models**

# Choose a model and measure performance

[Start](start.md) · [Files](files.md) · **Models** · [Projects](code.md) · [Tools](tools.md) · [Privacy](privacy.md) · [Help](help.md)

**Automatic** is the default for local Studio Chat. With one model installed, you can start working immediately. With several, BenchLM can switch models as the task changes. It only chooses installed models.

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
