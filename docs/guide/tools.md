[Vulcaris](../../README.md) / [User guide](../README.md) / **Tools**

# Connect coding tools and use the terminal

[Start](start.md) · [Files](files.md) · [Models](models.md) · [Projects](code.md) · **Tools** · [Privacy](privacy.md) · [Help](help.md)

## Choose which app starts the work

| You want to… | Start here | Where the model runs |
| --- | --- | --- |
| Keep your editor or CLI and use a local model | **Studio → Connect to Vulcaris** | Vulcaris serves the model on your computer. |
| Ask an installed agent to review a project | **Projects → Power** | The CLI configuration determines the provider. [Review permissions](../PROJECTS.md#agent-access). |
| Work entirely in a shell | **Vulcaris terminal** | The local engine serves your prompts. |

## Verify a coding client

1. In Studio, start a model that supports tool calls. Keep it running during the test.
2. Open **Connect to Vulcaris** in Basic or Power. Choose your client, copy the configuration and apply it in your client. Keep any existing settings and replace the API-key placeholder locally if authentication is enabled.
3. Choose **Test connection**. Vulcaris checks the running model, authenticated model listing and a completed short reply through that client's API protocol. An unauthorized response, wrong answer or incomplete reply fails the check.
4. Send the displayed test prompt **from that client**, then choose **Check client response**. Vulcaris looks for a new completed request using the model and API protocol. Clients with recognizable identifiers are matched by name. Check the answer in the client yourself, and expand **Recent requests** to review the request details.

If there is no local response, check whether the model is ready, verify the exact loopback port and model ID, and re-enter the configured key. Vulcaris does not launch or execute the client during either check. No key is included in the copied configuration.

| Client | Configuration |
| --- | --- |
| VS Code | [Custom Endpoint model](https://code.visualstudio.com/docs/agent-customization/model-providers), Chat Completions |
| Continue | [OpenAI-compatible YAML configuration](https://docs.continue.dev/customize/model-providers/top-level/openai) |
| Claude Code | Anthropic Messages, Command Prompt environment |
| Codex CLI | [Local Responses configuration](../GUIDE.md#codex-cli) |
| OpenCode | [Current custom provider](https://opencode.ai/docs/providers) or [OpenCode 1 walkthrough](../../examples/opencode/README.md) |
| Open WebUI | [OpenAI-compatible connection](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/starting-with-openai-compatible/), for a client running directly on the Windows host |
| Other clients | OpenAI-compatible base URL, key and model ID, plus Aider and Python SDK examples |

![A coding client sends a local request and Vulcaris displays the activity.](../images/codex-local-demo.gif)

A local model handles inference. The client still controls its own file access, commands and network activity. Chat routing does not select a model for that client.

[Codex configuration](../GUIDE.md#codex-cli) · [Claude Code configuration](../../README.md#claude-code) · [Other clients](../GUIDE.md#connect-coding-tools) · [MCP folder connector](../GUIDE.md#use-an-mcp-connector)

## Run a terminal session

Open PowerShell in the extracted Windows folder. With Studio closed, run the following command.

```powershell
.\vulcaris-cli.exe terminal
```

With the Python package installed, use `vulcaris terminal`. To connect to an existing server, add `--attach`.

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
