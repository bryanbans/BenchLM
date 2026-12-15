[BenchLM](../../README.md) / [User guide](../README.md) / **Help**

# Troubleshooting and common questions

[Start](start.md) · [Files](files.md) · [Models](models.md) · [Projects](code.md) · [Tools](tools.md) · [Privacy](privacy.md) · **Help**

[Setup](#setup-and-launch) · [Model choice](#model-choice) · [Files](#files-and-citations) · [Projects](#projects-and-clients)

## Setup and launch

**The ZIP opens but Studio won’t start.** Extract the full archive before launching **BenchLM.exe**. Review the WebView2 and Visual C++ prerequisites in `WINDOWS-NOTICES.md` in that folder. Check the [download checksum](start.md#set-up-studio) if extraction fails.

**I get sample replies.** If the model label says Demo, open **Models** and start a downloaded model. Use **Settings → Setup guide** if the engine has not been installed yet.

**The download won’t start.** Check disk space and network access. Offline Lock prevents downloads. If you need to remain offline, use a model already installed on the computer.

**The engine stops while loading.** Close other GPU-heavy applications and try a smaller model. In the [terminal](tools.md#run-a-terminal-session), inspect **Logs** and try `/cpu` for the active model. Use `/repair` for a damaged engine installation when connected.

**Restore a working Studio launch (source, planned v0.18.1).** After a completed local Studio reply, BenchLM saves the model launch settings and fingerprints locally. If a later launch fails, choose **Restore last working launch**. On desktop restart, BenchLM can reopen that launch when the saved preferences still match. It rechecks the model, projector, engine, hardware and available memory first; if a file or the PC changed, choose a model and check it again. Hashing large models may take time. Private Session replies do not update the saved launch. This record contains local model paths and settings, not prompts or answers.

## Model choice

**Automatic stopped switching.** Picking a model in the header or applying custom tuning selects Manual. Set **Model → Automatic** beside the prompt again. Confirm that you have more than one compatible model installed.

**Fastest took longer to answer.** Loading another model can outweigh faster generation on a short prompt. Try Manual to keep a model loaded. [Measure speed](models.md#give-routing-better-evidence) before comparing longer answers.

**My answer changed between runs.** Check the model beneath each reply. For a fair comparison, use the same prompt, source files and model in a fresh chat, then score the expected result with a [benchmark](models.md#compare-models-on-a-task).

## Files and citations

**The scan has no readable text.** Check that a vision model and its matching projector are installed. In Manual, start that model yourself. Reattach the file and check the OCR page count. Try a clear single page before importing a batch.

**A file has the same name as another source.** Give each version a distinct name before attaching it. Include that name in the question.

**The citation points to the wrong place.** Open the source, locate the relevant row or paragraph and ask for that specific section. Verify the value before pinning it. [Practice with a workbook](files.md#find-a-budget-overrun).

## Projects and clients

**Projects won’t open.** Projects needs localhost and saved history. Check Private Session before switching it off. Leave it on if you need an unsaved chat.

**A task stays queued.** Check the running thread first. After a restart, review the folder and choose **Resume** only if it is safe to repeat the task.

**My coding client responds but Studio shows no activity.** Verify the base URL, port and model ID. Run the [client check](tools.md#verify-a-coding-client) before trusting that the response came from your local model.

## Report a problem

[Open a GitHub issue](https://github.com/bryanbans/BenchLM/issues) with the BenchLM version, OS, model, steps to reproduce, expected result and actual result. Use a sample file where possible. Remove API keys, personal paths, prompts and document contents from screenshots and logs.

---

[← Privacy](privacy.md) · [All topics](../README.md)
