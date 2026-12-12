[BenchLM](../../README.md) / [User guide](../README.md) / **Tools**

# Connect coding tools and use the terminal

[Start](start.md) · [Files](files.md) · [Models](models.md) · [Projects](code.md) · **Tools** · [Privacy](privacy.md) · [Help](help.md)

## Choose which app starts the work

| You want to… | Start here | Where the model runs |
| --- | --- | --- |
| Keep your editor or CLI and use a local model | **Studio → Guides → Connect a coding tool** | BenchLM serves the model on your computer. |
| Ask an installed agent to review a project | **Projects → Power** | The CLI configuration determines the provider. [Review permissions](../PROJECTS.md#agent-access). |
| Work entirely in a shell | **BenchLM terminal** | The local engine serves your prompts. |

## Verify a coding client

1. In Studio, start a model that supports tool calls. Keep it running during the test.
2. Open **Guides → Connect a coding tool**. Choose Codex CLI or Claude Code. Use the endpoint, port and model ID shown for your session. If you configured an API key in BenchLM, use that key.
3. Apply the setup in the client. Send the guide’s test prompt **from that client**.
4. In **Power → Monitor & Logs**, look for a completed request from the expected client and model. If you see no request, recheck the endpoint before submitting any project files.

![A coding client sends a local request and BenchLM displays the activity.](../images/codex-local-demo.gif)

A local model handles inference. The client still controls its own file access, commands and network activity. Chat routing does not select a model for that client.

[Codex configuration](../GUIDE.md#codex-cli) · [Claude Code configuration](../../README.md#claude-code) · [Other clients](../GUIDE.md#connect-coding-tools) · [MCP folder connector](../GUIDE.md#use-an-mcp-connector)

## Run a terminal session

Open PowerShell in the extracted Windows folder. With Studio closed, run the following command.

```powershell
.\benchlm-cli.exe terminal
```

With the Python package installed, use `benchlm terminal`. To connect to an existing server, add `--attach`.

| Action | Key or command |
| --- | --- |
| Move between Chat, Models, Activity, Logs and Connect | **Tab** |
| Take the suggested next step in Models | **Enter** with an empty prompt |
| Stop a streaming response | `/cancel` |
| Clear this terminal conversation | `/clear` |
| Exit | `/quit` or **Ctrl + C** |

Exiting stops a server started by that terminal session. An attached server keeps running. [Terminal command reference](../GUIDE.md#terminal-workspace)

---

[← Projects](code.md) · [All topics](../README.md) · [Next → Control privacy and saved data](privacy.md)
