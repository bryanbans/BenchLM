# Ask a question about five files

[See this example at the end of the privacy video](https://bryanbans.github.io/Vulcaris/sop.html) · [Download the five sample files and prompts](https://github.com/bryanbans/Vulcaris/releases/download/v0.42.1/Vulcaris-project-review.zip)

You have two versions of a plan, a task list, meeting notes and a budget. Which dates still need to change? Can you afford the new work? Try it with fictional files before using your own.

## Try it on your PC

1. [Set up Vulcaris](../../docs/guide/start.md) and start a local text model. Turn on **Offline Lock** to block internet connections from Vulcaris.
2. Extract the ZIP. In a new Chat, attach only the five files in the `inputs` folder. Keep the prompts and example answers out of the attachments.
3. Paste this [question](prompt.txt).

> What changed between the original plan and the latest version, and what still needs attention? Check the schedule, decisions and budget. Show the math. Cite each finding. Keep it under 130 words.

4. Open the links beside the answer. Check that each passage supports the claim. Read the task list and notes for anything the answer missed.
5. Try the [more detailed question](guided.txt) in a fresh chat with the same five files. Does asking for specific details change the answer?

## Check the answer

| Open this file | What to look for |
| --- | --- |
| [Original plan](inputs/01-Original.pdf) | April 22, English only |
| [Revised plan](inputs/02-Revised.pdf) | April 15, English and Spanish |
| [Meeting notes](inputs/03-Notes.txt) | Alex must decide by March 12 whether to approve the quote. Approval is optional. |
| [Task list](inputs/04-Tasks.csv) | Publishing is still scheduled for April 22. Spanish testing is set for April 18, three days after the new launch. |
| [Budget](inputs/05-Budget.csv) | Of $5,000, the team has committed $4,600. The $650 quote would bring spending to $5,250, or $250 over budget. |

## What happened on our PC

The [recorded answer](answer.txt) identified the new date, Spanish requirement, late test and potential $250 overrun. It missed the old publishing task and left out Alex’s March 12 decision deadline. We opened links to all five files. The first date comparison linked directly to the revised plan only. The original plan was also linked at the end.

In a separate [guided answer](guided-answer.txt), the model flagged both task dates, identified Alex and March 12 and correctly calculated $400 left. It said Alex **must approve** the quote. The notes say Alex must **decide whether to approve** it. The distinction matters.

These are two individual responses from Qwen3 30B-A3B in Vulcaris 0.42.1 on Windows with Offline Lock on. The guided test ran first. The video shows the broader question. The files and prompt are reproducible. Generated wording, findings and citations can vary.

[How to check sources](../../docs/guide/files.md) · [Private sessions and local storage](../../docs/guide/privacy.md)
