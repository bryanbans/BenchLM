# Projects in BenchLM 0.9.0

Open **Projects** in the Studio sidebar. **← BenchLM Studio** returns to Chat or Models. The workspace runs inside the same local server. Projects has its own history and queue, separate from ordinary Chat and document Spaces.

## Try a two-thread workflow

1. Launch a model in Studio. Open Projects and use Scratch, or choose **＋ Folder** and paste the absolute path of a trusted local folder. Git is optional.
2. Ask Local to outline a change. Start **＋ New thread** while it runs. Queue another question. Switch back to watch the first reply. Ctrl or Command + Enter sends a prompt.
3. Use **Edit**, **↑**, or **Cancel** on waiting prompts. Stop requests are cooperative. Local inference may take until the next stream event to stop. Closing Projects leaves work running while the server is alive.
4. Search the selected project's titles and replies, pin ongoing tasks, or archive completed work. Archived threads can be restored or permanently deleted. **Fork here** copies the conversation up to a reply. **Hand off** puts that answer in the composer for editing before you switch agents.
5. After a server restart, interrupted and queued tasks wait for **Resume**. Inspect the checkout first. Resuming runs the prompt from the beginning and could repeat side effects.

Projects serializes top-level runs. It does not schedule ordinary Chat or other API clients. Keep the selected local model loaded until its jobs finish. Each task includes up to the last 16,000 characters of successful conversation history. Drafts stay in the current window. Threads, prompts, output and absolute paths are stored as plain JSON in `BENCHLM_HOME/projects.json` (normally `~/.benchlm/projects.json`). Use one server per home. Projects requires localhost and is unavailable in Private mode. Finish or cancel queued tasks before enabling Private mode.

## Files and branches

Browse folders, open UTF-8 text files up to 96 KB, and select text before **Insert excerpt**. With no selection, the first 12,000 characters are inserted. Review the prompt for secrets. The file list excludes links, .env files and common dependency directories. This filter does not govern what an external CLI can read. Local only sees text you supply and recent context.

**Git diff** shows status and tracked changes against HEAD, including edits made outside BenchLM. Untracked files appear in status. The patch preview stops at 120,000 characters. Refresh it after an agent runs.

**＋ Worktree** creates a branch from HEAD in `BENCHLM_HOME/worktrees`. Select that project to give a task a separate checkout. Uncommitted changes stay in the original folder. Commit or merge manually with Git. To remove a checkout, delete its archived threads after saving anything you need. BenchLM refuses dirty checkouts, ignored files and unexpected branch changes. It retains the Git branch. **Forget** removes an unused project link and leaves the original folder intact.

## Agent access

| Choice | What runs | Access |
| --- | --- | --- |
| Local | The current Studio model or a labeled demo | No automatic folder access |
| Codex | Installed Codex CLI via ephemeral exec | Read-only by default. Optional workspace-write for the lead in a managed worktree on Single or Auto review |
| Claude Code | Installed Claude CLI in print mode | Read, Grep and Glob with noninteractive permission checks |

Use a native CLI executable on PATH (`codex.exe` or `claude.exe` on Windows). Authenticate in the CLI first. Detection checks executable availability only. Enter a model ID to override a CLI default. The account, destination and supported models depend on the CLI configuration. This workflow is separate from pointing an external tool at BenchLM's local API.

**Approve run** allows the selected CLIs to process the task, recent conversation and workflow outputs, including results produced by queued tasks before this one. They may read files, use network services, run configured extensions and incur charges. Only approve trusted repositories and CLI configurations. These tools run under their own permissions outside BenchLM's Python sandbox. A worktree separates changes and is not a security boundary. Offline Lock blocks new external jobs and requests cancellation of active ones. It cannot firewall child processes or recall data already sent.

## Combine agents

- **Single** runs the selected lead once.
- **Auto review** sends the task and up to 24,000 characters of the draft to the reviewer. Both answers appear in the thread. Use Local twice for a second pass on one model.
- **Swarm** runs two distinct agents in parallel, one proposing a solution and one evaluating risks. The lead synthesizes their findings using up to 12,000 characters from each. The two original reports are retained. This is a fixed three-call workflow with no write mode.

Local replies stream. External results appear when each CLI exits. Each CLI call has a ten-minute timeout. Check the folder and provider before retrying failed jobs. A failed review can follow a successful edit. Stopping a task does not revert files.
