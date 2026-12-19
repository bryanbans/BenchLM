# Let an AI agent draft your meeting follow-up

[Watch the demo](https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/03-OpenCode.mp4) · [Read the sample notes](notes.txt) · [Open the task list](tasks.txt) · [Open the unsent email](email.txt)

A food drive has moved indoors. Who needs to do what? What should volunteers know? These are fictional notes. The example uses Vulcaris to run the model and OpenCode to write two local files. No message was sent.

## Try the task

For a quick preview, attach [notes.txt](notes.txt) to a new chat in Vulcaris and ask for both drafts in the reply. To have an agent actually save files, use the [OpenCode connection guide](../opencode/README.md) and a new disposable folder containing only a copy of the sample notes.

> Turn my notes into a checklist of who owes what by when and a short email to volunteers. Include the new location, hours and request for drivers. Leave out internal costs. Save both drafts. Do not send anything.

For the recorded run we used OpenCode 1.19.6 with Qwen 2.5 Coder 7B on Vulcaris 0.42.1 for Windows. The model also works with ordinary text. We used a temporary client profile and [these agent instructions](instructions.txt). The [sample configuration](opencode-demo.json) shows the provider, permissions and default port. Check the port in **Connect to Vulcaris** and use a separate profile for testing. Do not replace your regular settings.

We passed the notes as a file attachment and the [request](prompt.txt) as the message. From the disposable folder, with the sample configuration active and the local model running, you can try this in PowerShell.

```powershell
opencode run -m vulcaris/qwen2.5-coder-7b -f notes.txt -- "Turn my notes into a checklist of who owes what by when and a short email to volunteers. Include the new location, hours and request for drivers. Leave out internal costs. Save both drafts. Do not send anything."
```

Review the effective permissions before running. The configuration denies other tools and allows reads matching the notes filename and edits matching the two output filenames. The filename patterns can match other paths with the same ending. Use only a disposable folder and sample data. Client settings and network access are separate from Vulcaris’s Offline Lock.

## What actually happened

The video shows formatted excerpts from the OpenCode event log and the saved files, alongside recordings of Vulcaris. The example outputs here preserve the model’s wording.

- An earlier attempt tried to write to the source notes. OpenCode blocked that write. We revised the instructions. Another attempt wrote both files twice.
- The featured run took 6.1 seconds with the model already loaded. The agent made three edits in total, an initial edit to the checklist followed by writes to both drafts. The source notes were unchanged.
- **Check the checklist.** Both assigned tasks and deadlines are present. The draft also includes unrelated details and the $180 quote that should have been omitted. Remove that line before sharing.
- **Check the email.** The draft gives the library location, Saturday hours and request for two drivers. It excludes the price. We would add that the park is no longer the drop-off point.
- A later attempt with stricter wording produced neither file. Results vary. Check the output files before using them.

[See the separate coding example](../local-agent/README.md) · [Schedule a recurring report inside Vulcaris](../../docs/guide/workflows.md)
