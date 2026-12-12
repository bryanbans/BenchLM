[BenchLM](../../README.md) / [User guide](../README.md) / **Files**

# Chat with files and check sources

[Start](start.md) · **Files** · [Models](models.md) · [Projects](code.md) · [Tools](tools.md) · [Privacy](privacy.md) · [Help](help.md)

For a single question, use **+** beside the message box. For files you expect to revisit, create a **Private Space**. A Space keeps sources locally across conversations. [Private Session](privacy.md) is a separate history setting.

## Find a budget overrun

You can try this with fictional files before opening your own records.

1. In **Chat → Sample files**, choose **Find where a construction business is losing time**. You can also [inspect the sample files on GitHub](../../examples/construction-ops/).
2. Wait for the workbook to appear, then ask the question below.
3. Open the citation in the response. Find **Standby and Rush Breakdown** and compare the crew standby row with the answer.

> How much did crew standby exceed the Q3 budget? Show the subtraction and cite the cost summary on page 2 of the workbook.

![The workbook opens beside the answer so you can check the amounts and pin the finding.](../images/standby-demo.gif)

**Check your result.** $34,720 actual minus $3,000 budget gives **$31,720**. If you see $42,060, that includes rush costs too. If the answer is right but the citation opens the wrong sheet, ask for the sheet name and exact row before saving the result.

## Reuse sources across chats

1. Choose **+ New** beside **Private Spaces**. Give the Space a specific name such as *Quarterly cost reviews*.
2. Select **Spot gaps & build checklist** for an operations review. In **Assistant instructions**, try *“Include the filename and reporting period for each figure. Flag missing figures.”*
3. Choose **Create Space → + Add files**. Give different revisions distinct filenames so their citations are easy to tell apart.
4. Ask a question with a date or project name. Highlight a verified finding in the reply and choose **Pin to Brief**. Open **Brief** in the header to review what you saved.

For study notes, choose **Personal tutor** and ask for one question at a time. After each answer, ask the tutor to cite the passage it used.

## Read a scanned PDF

Attach the PDF in **Chat** with **Automatic** selected. A page made of pixels needs optical character recognition (OCR). BenchLM can use an installed vision model with its matching projector to read it. A PDF with selectable text usually skips that step.

Check the attachment’s OCR page count before asking about the contents. Studio handles up to **eight scanned pages per import**. Split longer scans into clearly named files. Check digits and names against the original page, especially on faint scans.

[Missing projector or unreadable scan](help.md#files-and-citations) · [Technical OCR instructions](../GUIDE.md#read-a-scanned-pdf-locally)

---

[← Start](start.md) · [All topics](../README.md) · [Next → Choose a model and measure performance](models.md)
