# Vulcaris changes

[Windows releases](https://github.com/bryanbans/Vulcaris/releases) · [Setup and verification](docs/guide/start.md) · [Test evidence](docs/ROADMAP-EVIDENCE.md)

## [0.42.1](https://github.com/bryanbans/Vulcaris/releases/tag/v0.42.1)

- Studio checks the local address and browser origin before serving private data or accepting workspace changes.
- Setup shows engine and model transfer progress, lists download sizes and requires a published SHA-256 for every engine archive.
- Chat displays simple Markdown tables. Copy and export retain the original text.
- Feedback identifies the operating system and installed engine more accurately. Review reports before posting them publicly.
- The Windows updater uses a stable repository ID and explains connection, missing installer and signature failures.
- Studio carries forward saved browser preferences. Existing models and profiles stay in place.

## [0.42.0](https://github.com/bryanbans/Vulcaris/releases/tag/v0.42.0)

The first Vulcaris release introduced the new desktop identity and reviewable first-run reports. [Moving from BenchLM requires one manual installation](docs/guide/start.md#upgrade-or-uninstall).

## Earlier releases

| Version | What changed |
| --- | --- |
| [0.41.0](https://github.com/bryanbans/Vulcaris/releases/tag/v0.41.0) | A failed first launch after an automatic update can offer the previous desktop version. |
| [0.40.0](https://github.com/bryanbans/Vulcaris/releases/tag/v0.40.0) | Check engine performance before switching builds and roll back the engine separately. |
| [0.39.0](https://github.com/bryanbans/Vulcaris/releases/tag/v0.39.0) | Recover supported tool calls returned as text, including streamed replies. |
| [0.38.0](https://github.com/bryanbans/Vulcaris/releases/tag/v0.38.0) | Repeat twelve tool-calling tasks from the CLI or Compare profiles. |

The installed Windows updater accepts stable releases only. A local candidate or GitHub prerelease requires manual testing. A version in source does not imply that an installer has been published.
