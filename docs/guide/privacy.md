[BenchLM](../../README.md) / [User guide](../README.md) / **Privacy**

# Control privacy and saved data

[Start](start.md) · [Files](files.md) · [Models](models.md) · [Projects](code.md) · [Tools](tools.md) · **Privacy** · [Help](help.md)

Open the privacy indicator in the Studio header. Its label changes with the current state. In **Privacy & network**, choose the control that matches what you need.

| Goal | What to use | What to remember |
| --- | --- | --- |
| Keep inference on this computer | An installed local model | A separate client or agent can still use its own network connection. |
| Block remote connections from BenchLM | **Offline Lock** | It blocks new external Projects runs. Other processes can still connect. |
| Keep new chat messages out of disk history | **Private Session** | Existing files and earlier saved history remain. Projects is unavailable. |
| Keep a collection for future questions | **Private Spaces** | Sources persist locally. A Space is different from a temporary session. |

## Try an offline session

1. While connected, install the engine and a model. For scans, also install the matching vision projector. Verify a local reply.
2. Finish outstanding external work. Turn on **Offline Lock**. Confirm the header shows **Locked**.
3. Disconnect from the network if you want to verify operation without connectivity. Start a new chat and ask about a local sample file.

![Studio answers with local files while the computer is disconnected.](../images/airplane-mode-demo.gif)

## Work without saving a new chat

Finish or cancel queued Projects work first. Enable **Private Session** before entering the prompt and look for the private indicator. Use a new chat. Turn the setting off when you want to save chat history again.

## Review before sharing

Use **Export redacted .md** for a draft with common sensitive patterns masked. Open it yourself and check names, identifying details, file paths and quoted text. Any file you export is a separate copy.

Projects keeps prompts, replies and folder paths in a local, unencrypted database. An older backup may retain deleted threads. [Check storage and backups](../PROJECTS.md#storage-and-upgrades) before sharing a device or moving your data.

---

[← Tools](tools.md) · [All topics](../README.md) · [Next → Troubleshooting and common questions](help.md)
