[BenchLM](../../README.md) / [User guide](../README.md) / **Start**

# Install and get your first answer

**Start** · [Files](files.md) · [Models](models.md) · [Projects](code.md) · [Tools](tools.md) · [Privacy](privacy.md) · [Help](help.md)

Start in **Basic** on Windows x64. You need a connection for the initial engine and model downloads. You can work offline once both are installed. For macOS or Ubuntu, check the [preview status and limitations](../PLATFORM-VALIDATION.md) first.

## Set up Studio

1. Open [Releases](https://github.com/bryanbans/BenchLM/releases/latest). Under **Assets**, choose the Windows x64 ZIP. The source archives are for developers.
2. Extract the whole ZIP into a folder you can write to. Open **BenchLM.exe** from that folder. Python is included in the packaged app.
3. Follow the setup guide. Install the engine, then pick one recommended model that fits. Start with a small text model for writing or code. For photos and scans choose a vision model and its matching projector.
4. Open **Chat**. Check the model name at the top. If you see **Demo**, open **Models** and start an installed model before testing.

<details>
<summary>Check the Windows download before extracting it</summary>

Download `windows-SHA256SUMS.txt` from the same release. In PowerShell, open the download folder and run this command using the ZIP filename you downloaded.

```powershell
Get-FileHash .\BenchLM-0.13.0-windows-x64.zip -Algorithm SHA256
```

Compare the entire hash with the line for that filename. If they differ, stop and download the matching files again.

</details>

## Try a question you can check

Leave **Model → Automatic** selected beside the message box. Paste this prompt and press **Enter**.

> I have ten minutes to photograph a meteor shower. Each exposure takes 60 seconds, followed by 2 seconds to save the photo. How many complete photos can I save? Show the calculation.

**Check the answer.** Nine photos take 558 seconds. Ten take 620 seconds, which exceeds the 600-second limit. If the model gives ten, ask it to include the save time after every shot.

Now ask *“What if I shorten each exposure to 10 seconds?”* in the same chat. Expect **50 photos**. Use **Shift + Enter** for a new line. Choose **New chat** when you want to leave the old conversation behind.

## Find your way around

| If you want to… | Open |
| --- | --- |
| Ask about one document | **Chat → +** |
| Reuse a set of files | **Private Spaces → + New** |
| Organize tasks in threads | **Projects** |
| Download or start a model | **Models** |
| Repeat initial setup | **Settings → Setup guide** |

Switch **Basic** to **Power** in the header for model tuning, Git, external agents and diagnostics. You can use automatic routing in either workspace.

[Setup stuck?](help.md#setup-and-launch) · [Build a live preview of the photo calculator](code.md#preview-a-small-app)

---

[All topics](../README.md) · [Next → Chat with files and check sources](files.md)
