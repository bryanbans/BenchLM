[Vulcaris](../../README.md) / [User guide](../README.md) / **Projects**

# Build an app and review code

[Start](start.md) · [Files](files.md) · [Models](models.md) · **Projects** · [Tools](tools.md) · [Privacy](privacy.md) · [Help](help.md)

Use **Chat** to try an idea. Use **Projects** to organize a review around a folder and keep follow-up work in separate threads. Projects uses the selected local model independently of Chat routing.

## Preview a small app

1. Open the [Nightshift starter and prompt](../../examples/nightshift/README.md#recreate-the-studio-demo) and follow the instructions for supplying the starter to Chat.
2. Ask for one self-contained HTML file. Review the returned code and choose **Preview**.
3. Try 30-second exposures with two seconds of saving time. A ten-minute session fits **18 complete photos**. Check that shortening the exposure increases the count.

![Changing the exposure slider recalculates the number of photos in the local preview.](../images/nightshift-demo.gif)

For Python, ask for the function and assertions together in one Python block. Review the code before choosing **Run in Sandbox** on Windows. A passing assertion checks that example only. [Check sandbox availability](../GUIDE.md#check-the-code-sandbox).

## Review a change in Projects

1. Start a model. Open **Projects** and choose **Scratch** to try a prompt without a folder, or **+ Folder** for a trusted checkout.
2. In **Power**, open **Git diff → Expand**. Select the changed lines you want reviewed and use **Insert excerpt**. Review the prompt for secrets. Local sees the text you supply and recent conversation.
3. Ask *“Which input makes this calculation fail? Give me one regression test with an expected result.”* Send with **Ctrl + Enter** or **⌘ + Enter**.
4. Choose **+ New thread** and queue a second task. For example, paste the same excerpt and ask for a plain-language explanation. Each thread has its own context.

![A local review uses a Git diff and queues work in a second thread.](../images/projects-demo.gif)

**Waiting for the second task?** Projects runs one top-level task at a time. Edit, reorder or cancel waiting prompts. After a restart, inspect the folder before choosing **Resume**. The task starts again and can repeat edits.

## Choose a review workflow

| Goal | Choice |
| --- | --- |
| Ask for one review | **Single** runs the lead once. |
| Check the first draft | **Auto review** adds a reviewer. Choose Local twice for two passes on the same model. |
| Compare two perspectives | **Swarm** runs two distinct agents in parallel, then the lead combines their findings. Writing is disabled. |

**Fork here** copies a thread through a reply. **Hand off** puts the answer in the composer so you can edit it before sending it elsewhere. Use **Find** or **Ctrl / ⌘ + K** to locate the thread later.

External agents may read files, send data to a provider and incur charges. Check [agent access](../PROJECTS.md#agent-access) before approving a run. A [worktree](../PROJECTS.md#files-and-branches) separates edits, but it does not isolate the process.

---

[← Models](models.md) · [All topics](../README.md) · [Next → Connect coding tools and use the terminal](tools.md)
