# Try OpenCode with a local Vulcaris model

For actual file edits, [run the two-file OpenCode refactor](../local-agent/README.md).

This Windows walkthrough checks that a prompt reaches your PC. It uses OpenCode 1.19.6 with tools denied. It does not test autonomous editing or shell execution.

1. Start **Qwen 2.5 Coder 7B** in Vulcaris Studio. Use the default loopback port 4141 and at least 8,192 tokens of context. Keep Studio open. This example assumes the local API does not require a key. If you use authentication, keep it enabled and configure credentials separately.
2. Save [vulcaris.json](vulcaris.json) as a separate file. Keep your existing OpenCode settings. Inspect the model ID and local address before starting.
3. From a new PowerShell window in the folder containing the file, run the following with OpenCode installed.

~~~powershell
$env:OPENCODE_CONFIG = (Resolve-Path .\vulcaris.json).Path
$env:OPENCODE_DISABLE_PROJECT_CONFIG = '1'
$env:OPENCODE_DISABLE_DEFAULT_PLUGINS = '1'
$env:OPENCODE_DISABLE_EXTERNAL_SKILLS = '1'
$env:OPENCODE_DISABLE_CLAUDE_CODE = '1'
$env:OPENCODE_DISABLE_MODELS_FETCH = '1'
$env:OPENCODE_DISABLE_AUTOUPDATE = '1'
opencode run -m vulcaris/qwen2.5-coder-7b "Reply only with the number equal to 17 times 23. Do not use tools."
~~~

Look for **391**. In Studio, switch to **Power → Monitor & Logs**. Expand the new **External client** request. Confirm the model, the Chat Completions endpoint and zero tool calls. OpenCode may send additional requests for session metadata. Close the PowerShell window to discard its environment overrides.

The example points both model settings at Vulcaris. OpenCode may merge user settings and has its own storage, plugins and network access. Vulcaris’s Offline Lock does not isolate other applications. Use an empty folder, nonsensitive prompts and a clean client profile for testing.

## What we verified

On Windows 11 with an RTX 5070 Ti, Vulcaris v0.23.2 served two arithmetic checks over the local API with Offline Lock enabled on a connected PC. Both returned 391. We used a separate OpenCode profile and a running 16K model with an 8K client limit.

A separate Nightshift coding prompt produced an incorrect formula. After clarifying that each frame takes the exposure plus two seconds and providing one example, the model returned the intended formula. This is a connectivity check, not a coding benchmark.
