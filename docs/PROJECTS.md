# Projects in Vulcaris

[User guide](README.md) · [Step-by-step code review](guide/code.md#review-a-change-in-projects)

Open **Projects** in the Studio sidebar. **← Vulcaris Studio** returns to Chat or Models. The workspace runs inside the same local server. Projects has its own history and queue, separate from ordinary Chat and document Spaces.

## Choose your workspace

**Basic** starts with Local. Select a template to prepare meeting actions, draft an email or weigh two options. Review the prompt before sending. **Demo** returns examples. Use **Open Models** for actual model responses.

**Power** exposes the lead agent, optional reviewer, workflow, model overrides, Git and worktrees. The setting is shared with Studio. Switching to Basic keeps your draft and sends new prompts through Local. It does not stop existing jobs. Previously saved Advanced settings open as Power.

**Find** or **Ctrl / Cmd + K** searches project names, thread titles and actions across folders. Use the arrow keys and Enter to select a result. Search in the left sidebar also matches reply text in the current project. On narrow screens, use Threads for the sidebar and Files for the project panel.

## Try a two-thread workflow

1. Launch a model in Studio. Open Projects and use Scratch, or choose **＋ Folder** and select a trusted local folder in the desktop picker. In a browser, paste its absolute path. Git is optional.
2. Ask Local to outline a change. Start **＋ New thread** while it runs. Queue another question. Switch back to watch the first reply. Ctrl or Command + Enter sends a prompt.
3. Use **Edit**, **↑**, or **Cancel** on waiting prompts. Stop requests are cooperative. Local inference may take until the next stream event to stop. Closing Projects leaves work running while the server is alive.
4. Search the selected project's titles and replies, pin ongoing tasks, or archive completed work. Archived threads can be restored or permanently deleted. **Fork here** copies the conversation up to a reply. **Hand off** puts that answer in the composer for editing before you switch agents.
5. After a server restart, interrupted and queued tasks wait for **Resume**. Inspect the checkout first. Resuming runs the prompt from the beginning and could repeat side effects.

Projects serializes top-level runs. It does not schedule ordinary Chat or other API clients. Keep the selected local model loaded until its jobs finish. Each task includes up to the last 16,000 characters of successful conversation history. Drafts stay in the current window. [Storage and upgrades](#storage-and-upgrades) covers local history. Use one server per home. Projects requires localhost and is unavailable in Private mode. Finish or cancel queued tasks before enabling Private mode.

## Files and branches

Filter the current folder by name, open UTF-8 text files up to 96 KB, and select text before **Insert excerpt**. With no selection, the first 12,000 characters are inserted. Review the prompt for secrets. The file list excludes links, .env files and common dependency directories. This filter does not govern what an external CLI can read. Local only sees text you supply and recent context.

In Power, **Git diff** shows status and tracked changes against HEAD, including edits made outside Vulcaris. Untracked files appear in status. The patch preview stops at 120,000 characters. Refresh it after an agent runs. **Expand** opens a large viewer with highlighted additions and removals. Escape returns to the compact view.

**＋ Worktree** creates a branch from HEAD in `VULCARIS_HOME/worktrees`. Select that project to give a task a separate checkout. Uncommitted changes stay in the original folder. Commit or merge manually with Git. To remove a checkout, delete its archived threads after saving anything you need. Vulcaris refuses dirty checkouts, ignored files and unexpected branch changes. It retains the Git branch. **Forget** removes an unused project link and leaves the original folder intact.

## Agent access

| Choice | What runs | Access |
| --- | --- | --- |
| Local | The current Studio model or a labeled demo | No automatic folder access |
| Codex | Installed Codex CLI via ephemeral exec | Read-only by default. Optional workspace-write for the lead in a managed worktree on Single or Auto review |
| Claude Code | Installed Claude CLI in print mode | Read, Grep and Glob with noninteractive permission checks |

Use a native CLI executable on PATH (`codex.exe` or `claude.exe` on Windows). Authenticate in the CLI first. Detection checks executable availability only. Enter a model ID to override a CLI default. The account, destination and supported models depend on the CLI configuration. This workflow is separate from pointing an external tool at Vulcaris's local API.

**Approve run** allows the selected CLIs to process the task, recent conversation and workflow outputs, including results produced by queued tasks before this one. They may read files, use network services, run configured extensions and incur charges. Only approve trusted repositories and CLI configurations. These tools run under their own permissions outside Vulcaris's Python sandbox. A worktree separates changes and is not a security boundary. Offline Lock blocks new external jobs and requests cancellation of active ones. It cannot firewall child processes or recall data already sent.

## Combine agents

- **Single** runs the selected lead once.
- **Auto review** sends the task and up to 24,000 characters of the draft to the reviewer. Both answers appear in the thread. Use Local twice for a second pass on one model.
- **Swarm** runs two distinct agents in parallel, one proposing a solution and one evaluating risks. The lead synthesizes their findings using up to 12,000 characters from each. The two original reports are retained. This is a fixed three-call workflow with no write mode.

Local replies stream. External results appear when each CLI exits. Each CLI call has a ten-minute timeout. Check the folder and provider before retrying failed jobs. A failed review can follow a successful edit. Stopping a task does not revert files.

## Storage and upgrades

Projects opens **`VULCARIS_HOME/projects.sqlite3`** (normally `~/.vulcaris/projects.sqlite3`). The database stores threads, prompts, replies, folder paths, queue and search index in unencrypted form. Keep it in a private user directory. Stop the server before copying the database.

On first use, Vulcaris imports the existing `projects.json` in a transaction. It keeps that file untouched as a backup. Check your history before retiring the old file. **Deleting a migrated thread does not erase its copy in the backup.** Older versions read that backup and cannot see newer changes. Running both versions against the same home can create diverging histories. If the database is removed while the JSON backup remains, the next startup imports the backup again.

The sidebar loads thread summaries and opens messages on demand. Changes wake a waiting request and the client merges changed threads. Search uses a local SQLite FTS5 trigram index where available. One- and two-character searches and SQLite builds without trigram support use a literal scan. No query is sent to a model.
