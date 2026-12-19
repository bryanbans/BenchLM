# Turn a stack of shop procedures into one daily SOP

A print shop owner has a problem before the first batch starts. Finance requires cleared deposits on every job. The press instructions let rush jobs through without one. The owner needs one repeatable handoff for staff, without circulating the private ledger.

This fictional case uses three standard operating procedures (SOPs), one method of procedure (MOP) and a CSV. The source files deliberately disagree. The owner supplies the policy decision.

## Try the five files

1. Save the five [input files](inputs/) locally. Keep the prompts and expected results outside the input folder. Start a local model in Vulcaris and enable **Offline Lock**. For a repeatable comparison, choose **Manual** beside the prompt and confirm the loaded model.
2. In a fresh Chat, attach all five files. Paste the [first prompt](prompt.txt). Look for the four times, each responsible role, the stop rules and a separate board. Open the citations for [Finance](inputs/02-Deposits-SOP.txt) and [the press](inputs/03-Press-MOP.txt). Check the actual words before deciding which rule controls.
3. In the same chat, paste the [sample owner decision](review.txt). It explicitly supersedes the rush exception. Verify that the press instructions and the board agree. Compare the steps with the [printable reference sheet](shift-sheet.html). Save the HTML locally and open it in a browser to check off tasks or print one copy per shift.
4. Check each row against the [ledger](inputs/05-Private-ledger.csv). Only share the reviewed staff sheet. The chat, private audit table, source links and ledger stay with the reviewer. Release means permission to begin setup. The press lead must still match the revision and approve the test sheet.

## Owner’s answer key

| Job | Current written approval | Deposit complete | Setup decision |
| --- | --- | --- | --- |
| P-101 | Yes | Yes | RELEASE |
| P-102 | Yes | No | HOLD even though it is urgent |
| P-103 | No | Yes | HOLD until written approval |

Check the full sequence against [order intake](inputs/01-Orders-SOP.txt), Finance, the press instructions and [handover](inputs/04-Handover-SOP.txt). A draft fails review if it permits an unpaid rush job, skips proof approval, omits a stop condition or shares amounts with staff. The reusable SOP stays separate from each day’s changing board.

## What the models did

We tested Vulcaris 0.42.1 on Windows with one RTX 5070 Ti (16 GiB), local Q4_K_M models and Offline Lock. These are observations from a small sample, not estimates of reliability.

- **Qwen3 30B-A3B, Manual.** In [one first draft](results/30b-first.txt), the model cited both sides of the conflict and got all three decisions right. We opened nine citation links covering all five files. After the owner decision, the [revised draft](results/30b-revised.txt) included four timed steps, all three correct decisions and no dollar amounts. It omitted the explicit instruction to notify the coordinator on a mismatch. The reference sheet restores it. The automated sequence took 34.4 seconds from attaching files through the second answer, including opening the initial citations. It excludes model loading, human reading and approval.
- **Qwen 2.5 Coder 7B.** Three first drafts each released a job that should have been held. One of these runs used Automatic routing that selected 7B after 30B had been loaded. The [second draft attempt](results/7b-first.txt) released P-102. The [follow-up](results/7b-revised.txt) corrected the board but still told the press lead to start unpaid rush jobs. Another follow-up marked the paid P-103 deposit incomplete. Check both the procedure and the board.

The results are visible answer text, with trailing spaces removed. The [staff sheet](shift-sheet.html) is an independently prepared answer key, not a model export. It contains no ledger balances and sends no data. Checkmarks last only for the current page.

## Make it yours

Start with copies of your current procedures. Identify who resolves exceptions, list what staff may see and substitute a redacted export for any unnecessary financial details. Keep original records unchanged. In a [Private Space](../../docs/guide/files.md), check which passages the model actually received. For recurring updates, try a [Daily risk briefing](../../docs/guide/workflows.md) with **Dry run** and **Review each run**. Keep changes as drafts until the responsible person signs off. Offline Lock controls Vulcaris network access. [Saved local databases are unencrypted](../../docs/guide/privacy.md).
