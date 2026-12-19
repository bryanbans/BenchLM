[Vulcaris](../README.md) / **Code signing policy**

# Code signing policy

> **Status:** Vulcaris is applying to SignPath Foundation's open-source program. Until a release says it is signed, the Windows installer and ZIP are unsigned. Verify them against `windows-SHA256SUMS.txt`, which is signed (`windows-SHA256SUMS.txt.sig`). See [Verify the Windows download](guide/start.md#verify-the-windows-download).

Once accepted, signed releases credit SignPath as follows:

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## What is signed

Signed releases sign `Vulcaris.exe`, `vulcaris-cli.exe` and the Windows installer `Vulcaris-<version>-windows-x64-setup.exe`. Each is built from this repository's tagged source by the [Windows release build](../.github/workflows/windows-release.yml) on GitHub Actions. The build environment is installed from [hash-pinned requirements](../packaging/windows-build.txt), and every other build input is downloaded and checked against a recorded SHA-256. Signing happens only in that workflow. Nothing built on a personal computer is signed.

Vulcaris signs only its own programs. These are not signed by Vulcaris:

- **The llama.cpp engine**, which Vulcaris downloads from [ggml-org/llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) when you set up or update the engine. Each file is checked against the SHA-256 that llama.cpp publishes.
- **Models**, which you choose and download from Hugging Face. Catalog models are checked against a pinned SHA-256.
- **Third-party components** bundled in the app, listed with their licenses in `WINDOWS-NOTICES.md` and the `licenses` folder of each release.

## Team and roles

Vulcaris has one maintainer, who holds every role.

| Role | Who |
| --- | --- |
| Authors (committers) | [bryanbans](https://github.com/bryanbans) |
| Reviewers | [bryanbans](https://github.com/bryanbans) |
| Approvers | [bryanbans](https://github.com/bryanbans) |

Contributions from others are reviewed by the maintainer before they are merged. Every signing request is approved manually by an approver for each release. All team members use multi-factor authentication for GitHub and SignPath.

## Privacy

Vulcaris runs models on your computer. It has no accounts, telemetry or analytics, and it does not send your prompts, files or conversations anywhere unless you ask it to.

Vulcaris connects to other systems only when you start something that needs them:

| When | Connects to | Sends |
| --- | --- | --- |
| You set up, check for or update the engine | GitHub (`api.github.com`, `github.com`) | Standard web requests for the llama.cpp release list and files |
| You search for or download a model | Hugging Face (`huggingface.co`) | Your search text, and requests for the files you chose |
| You check for app updates, or turn on automatic updates | GitHub | Standard web requests for Vulcaris's latest release |
| You run an external coding agent or connect a tool server in Projects | The agent or server you chose | What you approve for that run. That agent's or server's own privacy policy applies. |

**Offline Lock** blocks all of these. See [Control privacy and saved data](guide/privacy.md). Web requests to GitHub and Hugging Face are covered by the [GitHub](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement) and [Hugging Face](https://huggingface.co/privacy) privacy policies.
