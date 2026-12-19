[Vulcaris](../../README.md) / [User guide](../README.md) / **Workflows**

# Automate local reports

Use **Workflows** in the Studio sidebar to turn project documents into recurring drafts. Start with **Friday executive review**, **Daily risk briefing**, **Decision digest** or **Custom report**. The editor is available in Basic and Power. Power opens the resource controls by default.

## Try a Friday review

For a quick start in Basic, [download two sample notes and follow the one-minute demo](../../examples/weekly-review/README.md). To compare two versions of a report, try the exercise below.

1. Create a [Private Space](files.md#reuse-sources-across-chats) called *Observatory upgrade*. Attach two text files. In `Optics.md`, write “Avery must sign off on mirror alignment by December 18. Opening the dome is blocked until sign-off.” In `Schedule.txt`, write “Mount installation is complete. Instrument checks start December 22. Owner Caleb.”
2. Open **Workflows**. Choose **+ New workflow** if you already have one. Select **Friday executive review**, your Space, **Weekly**, **Friday** and a local time. For a [linked folder](files.md#living-knowledge-base), check **Include the linked folder** only if you want to include that index.
3. Choose **Dry run**. Expand the numbered passages and verify coverage. This reads local sources without starting a model or saving a report. Go back and adjust the instructions or passage count as needed.
4. Choose a local model. An installed selection can start when the engine is idle. **Use loaded model only** requires a running local model at execution. A workflow never replaces a different loaded model. Confirm document access and local storage, then choose **Save workflow**.
5. Choose **Run now** and confirm. Open **Read report** in **Execution history**. Use a numbered citation or **Inspect** to check what the model read. Verify the owners, blockers and dates. Save a Markdown copy if you need one.
6. Update the optics file to “Avery signed off on mirror alignment. Priya will finish the safety checklist by December 20.” For attachments, remove the previous file and add its replacement using the same name. For a linked folder, wait for sync. Run again. Look for **1 updated** in the coverage summary. Check that the new task appears in the action list and the old blocker is resolved.

![Workflow editor with the Friday review, Space, time, approval policy and resource controls](../images/workflows-editor.png)

## Review a scheduled run

**Review each run** is the default. A sidebar badge indicates pending approvals. Open the workflow, choose **Review sources**, then expand the evidence. **Approve and run** allows one generation. **Reject** records that decision without generating a report. If the selected passages or comparison summary change after approval, the run fails. Check the updated sources before retrying.

![A scheduled run awaiting review beside the previous execution](../images/workflows-review.png)

**Run automatically** requires separate consent. Runs produce local drafts. They cannot email a report, edit the source folder, invoke agents, run scripts or retrieve personal memory. **Pause** suspends the schedule. **Resume** calculates a new next run. Use **Cancel run** for queued or running work. Cancelling generation disconnects that request. Model startup can still finish, and a loaded model can remain resident.

## Compare reports and check evidence

- Weekly reviews prefer the most recent retained success from the previous Monday–Sunday period. When unavailable, the most recent retained success is used. Other schedules use the latest success. Manual runs also count. The comparison date is shown. With no baseline, the first report stands alone.
- Vulcaris compares indexed filenames and versions. A rename counts as a removal and an addition. The report uses one passage of up to 800 characters per selected document, prioritizing new and changed sources and then keyword relevance. A previous report contributes up to 3,200 characters. The coverage summary distinguishes the sample from the file inventory.
- Model-generated claims can be incomplete or wrong. Open source references before acting. Changed or removed passages can become unavailable. If a report is cut short, adjust the output limit. Editing and saving a workflow starts a fresh comparison baseline. Old reports stay in history within the retention limit.

## Limits and missed runs

| Control | Default | Range |
| --- | ---: | ---: |
| Document passages | 6 | 1–24 |
| Output tokens | 768 | 128–2,048 |
| Time per execution | 180 seconds | 15–600 seconds |
| Finished runs retained | 12 | 2–50 |

Studio checks the schedule roughly every 15 seconds while running. Choose daily, weekdays, weekly or on demand. Times follow the computer’s local clock. Keep Studio open and the computer awake for unattended work. Missed occurrences coalesce into one review request. Pending work does not accumulate duplicates. A long queue delay can also require review. A manual run does not move the next scheduled time.

One workflow runs at a time. Other local work can delay startup. The execution timer begins when a run starts, including model loading. If the chosen model is unavailable or has too little context, check **Models**, reduce passages or raise the time limit, then try **Run now**. Interrupted work is recorded after its deadline instead of being silently replayed.

**Private Session** stops workflow generation and suspends scheduling. Schedules, report drafts, file references and comparison metadata live in unencrypted `workflows.sqlite3` in Vulcaris home. **Clear history** removes finished runs and the comparison baseline. **Delete** removes the workflow and its history. Deleting a Space does not erase existing workflow reports. Exports and backups are separate copies.

[All topics](../README.md) · [Privacy](privacy.md) · [Troubleshooting](help.md)
