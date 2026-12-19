# Real-life workflows in Vulcaris

**[Make a weekly update in Basic mode](weekly-review/README.md)** — Give Vulcaris two notes and check the assignments, deadlines and a possible delay. Everything happens inside Vulcaris.

**[Turn notes into two drafts with OpenCode](meeting-notes/README.md)** — Give an agent sample meeting notes. Check the deadlines in its task list and review the email before sharing.

**[Ask questions about five files](project-review/README.md)** — Compare two plans, a task list, a budget and meeting notes. Check each answer against the original files.

**[One daily SOP from five private files](daily-sop/README.md)** — Resolve a conflict between the order desk, Finance and the press, then check a staff board against a ledger. [Check a private letter](private-documents/README.md) for a shorter exercise, or [run OpenCode locally](local-agent/README.md) to verify a two-file refactor. These examples are separate downloads.

Open **Chat → Sample files** in Vulcaris to explore the built-in fictional document sets. After downloading the engine and a model, you can work through the files offline.

**[Nightshift camera planner](nightshift/README.md)** is a separate coding example. Finish a live HTML preview, review a Python timing bug and turn it into a repeatable model comparison.

---

## 1. Construction company owner · Find where your business is losing time

A construction company has detailed procedures for purchasing and job starts, yet crews still arrive at 6:30 a.m. without the materials they need.

**Folder:** [`examples/construction-ops/`](construction-ops/)
- [`Purchasing-SOP.docx`](construction-ops/Purchasing-SOP.docx) — Word procedure for PO release, vendor confirmations, rush supply runs, and yard deliveries
- [`Job-Start-Procedure.pdf`](construction-ops/Job-Start-Procedure.pdf) — Multi-page PDF crew dispatch & field superintendent rules
- [`Q3-Job-Cost-Report.xlsx`](construction-ops/Q3-Job-Cost-Report.xlsx) — Two-sheet Excel job-cost report (`Job Margin Summary` and `Standby and Rush Breakdown`)

**Try this prompt (Mode: *Spot gaps & build checklist*):**
> Work through our Purchasing SOP, Job-Start Procedure, and Q3 Job-Cost Report together. 1) Who is currently supposed to confirm materials are physically on site before we send the crew, and where is the handoff breaking? 2) Which jobs lost the most gross margin to crew standby and rush supplier orders? 3) Draft a 5-point 24-hour pre-dispatch checklist for our Project Managers and Superintendents, citing exact files and pages.

**What to look for:** Purchasing marks a PO `RELEASED - COMPLETE` on vendor email without checking site drop-off (`Purchasing-SOP.docx, p. 1–2`), while Field Ops dispatches 6:30 a.m. crews assuming `RELEASED - COMPLETE` means physically staged (`Job-Start-Procedure.pdf, p. 1–2`). In Q3, standby labor and rush orders leaked `$42,060` over budget, led by Mercer Warehouse TI (`-$29,280`) and Oakridge Dental Clinic (`-$23,520`). Pin the 5-point checklist to your **Working Brief** and print it for your supervisors.

---

## 2. Law student · Turn a semester of notes into a personal tutor

A law student wants to compare how two classic remedies cases apply the same doctrine, test herself on a fresh fact pattern one step at a time, and see which page of her notes to revisit.

**Folder:** [`examples/law-school-tutor/`](law-school-tutor/)
- [`Contracts-Case-Briefs.pdf`](law-school-tutor/Contracts-Case-Briefs.pdf) — Multi-page PDF briefs covering *Hadley v. Baxendale*, *Jacob & Youngs v. Kent*, and *Peevyhouse v. Garland Coal*
- [`Remedies-Class-Notes.docx`](law-school-tutor/Remedies-Class-Notes.docx) — Word lecture notes with Prof. Chen's 4-factor expectation damages test and exam traps

**Try this prompt (Mode: *Personal tutor*):**
> Using only my Contracts Case Briefs and Remedies Class Notes, first compare in 4 bullet points how *Jacob & Youngs v. Kent* and *Peevyhouse v. Garland Coal* decide between cost-of-completion and diminution-in-value damages (cite pages). Then give me ONE new short fact pattern testing that boundary and wait for my answer before grading me or telling me which note to revisit.

**What to look for:** The model compares innocent encased-pipe oversight vs. willful omission of a bargained-for restoration clause, gives you one new fact pattern, and **waits** for your analysis. Reply with an intentionally incomplete answer (for example, looking only at dollar disproportion) to watch it point you back to the exact exam-trap checklist in `Remedies-Class-Notes.docx, p. 2`.

---

## 3. Retiree · Walk into retirement appointments with better questions

A retiree is sorting through health benefits paperwork, account statements, and estate planning notes containing personal IDs and account numbers—and wants clear, organized questions for three upcoming appointments.

**Folder:** [`examples/retirement-prep/`](retirement-prep/)
- [`Health-Benefits-Summary.pdf`](retirement-prep/Health-Benefits-Summary.pdf) — Multi-page PDF retiree coverage summary (Medicare Part B coordination, out-of-network balance billing, dental/hearing deadline)
- [`Retirement-Accounts-Overview.xlsx`](retirement-prep/Retirement-Accounts-Overview.xlsx) — Two-sheet Excel workbook (`Retirement Accounts` and `Pension Election Options`)
- [`Revocable-Trust-Draft-Notes.docx`](retirement-prep/Revocable-Trust-Draft-Notes.docx) — Word summary of a draft living trust and springing power-of-attorney clause

**Try this prompt (Mode: *Prepare questions & figures*):**
> Help me prepare for three upcoming appointments using my folder. Group your output into three clear sections: 1) Questions for my Health Insurer (flag enrollment deadlines and out-of-network traps), 2) Key Figures & Elections to review with my Financial Adviser, and 3) Unclear provisions to clarify with my Estate Attorney. Cite the exact file and page for every item.

**What to look for:** Catches "deemed Medicare Part B" secondary coordination, uncapped out-of-network specialist billing, the one-time Dec 18 Dental/Hearing waiver trap, pension joint-and-survivor pop-up figures, outdated 2009 estate contingent beneficiaries on retirement accounts, and the two-physician springing POA delay. Click **Pin to Brief**, turn on **Mask personal IDs**, and watch synthetic SSNs, Member IDs, and account numbers scrub automatically before printing!

---

## Additional quick text exercises

- **Print shop morning dispatch:** [`print-shop-queue.txt`](print-shop-queue.txt) + [`print-shop-rules.txt`](print-shop-rules.txt)
- **Field study causal reasoning:** [`study-field-notes.txt`](study-field-notes.txt) + [`study-rubric.txt`](study-rubric.txt)
- **Household weekly planner:** [`household-inbox.txt`](household-inbox.txt) + [`weekly-availability.txt`](weekly-availability.txt)
