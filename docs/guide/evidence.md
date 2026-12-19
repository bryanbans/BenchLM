# Evidence-based answers

[User guide](../README.md) · [Files and citations](files.md)

Choose a response mode beside **Memory** in Chat. The choice applies when you send a message. New chats start in General. Reopening a saved chat restores the last answer’s mode. Each answer shows its own mode.

| Mode | When to use it | What to expect |
| --- | --- | --- |
| General | Brainstorm or ask a follow-up | Normal assistance, including any files you supply |
| Grounded | Explain a policy in plain language | The model prioritizes files and is asked to distinguish outside information |
| Strict | Find the actual wording | Vulcaris builds a response from selected source excerpts with page links or declines |
| Research | Reconcile competing accounts | The model compares sources, looks for conflicts and gaps, and suggests what to check |

## Try a deadline review

1. Attach two files or open a [Space](files.md) with sources. Give files distinct names.
2. Choose **Strict** and ask “Who must sign off on mirror alignment?” Open each page link to check the wording in context.
3. Choose **Research** and ask “Compare the mirror alignment deadlines. Where do the documents disagree, and which decision is missing?” Use **Review supplied evidence** to open the retrieved pages even if the model omitted a citation. This list also appears in Grounded.
4. Ask a complete question in Strict or Research. Both omit prior conversation turns and memory from the answer request. Strict also replaces custom instructions with a passage selection task. Switch to Grounded to continue conversationally.

![Two cited excerpts give different dates for the same sign-off](../images/evidence-strict.png)

## What the checks cover

Strict needs readable text. Use OCR for scans and remove image attachments. The local model selects up to six numbered passages. Vulcaris validates the IDs and copies the corresponding text with normalized whitespace. It never displays generated commentary as a Strict answer. Empty or malformed selections produce a fallback. If a source is missing, the draft stays in place.

An extract proves what the retrieved text says. Selection can miss relevant passages or return unrelated text. Check surrounding conditions, dates, OCR quality and source authority. Strict skips sentences over 1,200 characters and filenames containing a closing square bracket. Try shorter sections for dense tables. Retrieval is limited by the model’s context window. A missing result does not prove absence across the full collection.

Grounded and Research are model instructions. Models can miss conflicts, misquote or cite a page that does not support a claim. The source count describes supplied files. It does not measure confidence. Research works on supplied material without web searches.

Saved chats can contain quotes even after a source changes or is removed. Use Private Session for temporary conversations. Linked folders are unavailable there.
